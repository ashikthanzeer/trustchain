from __future__ import annotations

import uuid
from datetime import datetime, timezone

from app.config_loader import DomainRegistry
from app.db.repository import TrustChainRepository
from app.engine.attribution import attribute_outcome
from app.engine.auditor import run_pre_decision_audit
from app.engine.calibration import compute_damped_ewma_penalty
from app.engine.confidence import compute_confidence_and_verdict
from app.engine.extractor import extract_all_claims
from app.engine.graph_builder import build_evidence_graph
from app.engine.ingestion import ingest_raw_document
from app.engine.policy import evaluate_policies
from app.engine.verifier import verify_extracted_claims
from app.llm.gateway import LLMGateway
from app.models import (
    IngestedDocument,
    OutcomeAttributionResult,
    OutcomeSubmission,
    ProofBundle,
    ProofBundlePayload,
    RawDocumentInput,
    RootCauseCategory,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class TrustChainEngine:
    def __init__(
        self,
        registry: DomainRegistry,
        repository: TrustChainRepository,
        gateway: LLMGateway,
    ) -> None:
        self.registry = registry
        self.repository = repository
        self.gateway = gateway
        self.repository.seed_domain_sources(self.registry.list_domains())

    def evaluate_documents(
        self,
        domain_id: str,
        documents: list[RawDocumentInput],
        scenario_label: str | None = None,
    ) -> ProofBundle:
        ingested = [ingest_raw_document(doc) for doc in documents]
        return self.evaluate_ingested_documents(
            domain_id=domain_id,
            ingested_docs=ingested,
            scenario_label=scenario_label,
        )

    def evaluate_ingested_documents(
        self,
        domain_id: str,
        ingested_docs: list[IngestedDocument],
        scenario_label: str | None = None,
    ) -> ProofBundle:
        domain = self.registry.get(domain_id)
        source_weights = self.repository.get_source_weights(domain.domain_id)

        # Layer 1: Grounded extraction + deterministic verbatim-quote verification
        extracted_claims, extract_meta = extract_all_claims(ingested_docs, domain, self.gateway)
        verified_claims, extraction_warnings = verify_extracted_claims(
            claims=extracted_claims,
            documents=ingested_docs,
            domain=domain,
            source_weights=source_weights,
        )

        # Layer 3: Two-tier pre-decision auditor + missing-information detector
        audit_report, active_meta = run_pre_decision_audit(
            claims=verified_claims,
            extraction_warnings=extraction_warnings,
            domain=domain,
            gateway=self.gateway,
            initial_model_meta=extract_meta,
        )

        # Layer 4: Deterministic hard policy engine + decomposed confidence & escalation gate
        policy_eval = evaluate_policies(verified_claims, domain)
        h_cal = self.repository.compute_historical_calibration(domain)
        confidence, verdict, verdict_summary = compute_confidence_and_verdict(
            claims=verified_claims,
            audit_report=audit_report,
            policy_eval=policy_eval,
            domain=domain,
            historical_calibration=h_cal,
        )

        # Layer 2: Provenance-first Evidence Graph (DAG) serialized with verdict metadata
        evidence_graph = build_evidence_graph(
            claims=verified_claims,
            audit_report=audit_report,
            domain=domain,
            verdict=verdict,
            confidence_score=confidence.composite_score,
        )

        # Layer 5: Tamper-evident SHA-256 hash-chained Proof Bundle
        decision_id = f"dec_{uuid.uuid4().hex[:10]}"
        created_at = _utc_now_iso()
        input_hashes = {doc.source_id: doc.content_sha256 for doc in ingested_docs}

        def _build_payload(prev_hash: str) -> ProofBundlePayload:
            return ProofBundlePayload(
                decision_id=decision_id,
                created_at=created_at,
                domain_id=domain.domain_id,
                domain_name=domain.name,
                policy_version=domain.version,
                scenario_label=scenario_label,
                input_hashes=input_hashes,
                evidence_graph=evidence_graph,
                audit_report=audit_report,
                policy_evaluation=policy_eval,
                confidence=confidence,
                verdict=verdict,
                verdict_summary=verdict_summary,
                model_metadata=active_meta,
                prev_hash=prev_hash,
            )

        return self.repository.commit_proof_bundle(_build_payload)

    def submit_outcome(self, submission: OutcomeSubmission) -> OutcomeAttributionResult:
        bundle = self.repository.get_bundle(submission.decision_id)
        if bundle is None:
            raise KeyError(f"Decision '{submission.decision_id}' not found")

        domain = self.registry.get(bundle.domain_id)
        result = attribute_outcome(bundle, submission, domain)

        # Layer 6: Damped EWMA recalibration ONLY on DATA_SOURCE_ERROR (zero penalty on EXTERNAL_SHOCK)
        if result.root_cause == RootCauseCategory.DATA_SOURCE_ERROR and result.implicated_source_id:
            source_id = result.implicated_source_id
            weights = self.repository.get_source_weights(domain.domain_id)
            src_map = domain.source_map()
            base_w = src_map[source_id].base_trust_weight if source_id in src_map else 0.70
            display_name = src_map[source_id].display_name if source_id in src_map else source_id.upper()
            current_w = weights.get(source_id, base_w)

            weight_delta = compute_damped_ewma_penalty(
                source_id=source_id,
                source_display_name=display_name,
                current_weight=current_w,
                config=domain.calibration,
            )
            self.repository.update_source_weight(
                domain_id=domain.domain_id,
                source_id=source_id,
                new_weight=weight_delta.new_weight,
                display_name=display_name,
                base_weight=base_w,
            )
            result = result.model_copy(update={"weight_delta": weight_delta})

        self.repository.save_outcome_event(result)
        return result
