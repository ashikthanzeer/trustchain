from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from sqlalchemy import delete, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import OutcomeEventRow, ProofBundleRow, SourceWeightRow, build_session_factory
from app.engine.proof_bundle import GENESIS_HASH, seal_proof_bundle, verify_bundle_chain
from app.models import (
    ChainVerificationResult,
    DomainConfig,
    OutcomeAttributionResult,
    ProofBundle,
    ProofBundlePayload,
    ProofBundleSummary,
    SourceTrustRecord,
    Verdict,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class TrustChainRepository:
    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.session_factory: sessionmaker[Session] = build_session_factory(engine)
        self._is_sqlite = engine.dialect.name == "sqlite"
        self._is_postgres = engine.dialect.name == "postgresql"

    def seed_domain_sources(self, domains: list[DomainConfig]) -> None:
        now = _utc_now_iso()
        with self.session_factory() as session:
            for domain in domains:
                for src in domain.sources:
                    existing = session.get(SourceWeightRow, (domain.domain_id, src.source_id))
                    if existing is None:
                        session.add(
                            SourceWeightRow(
                                domain_id=domain.domain_id,
                                source_id=src.source_id,
                                display_name=src.display_name,
                                trust_weight=src.base_trust_weight,
                                base_weight=src.base_trust_weight,
                                updated_at=now,
                            )
                        )
            session.commit()

    def get_source_weights(self, domain_id: str) -> dict[str, float]:
        with self.session_factory() as session:
            rows = session.scalars(
                select(SourceWeightRow).where(SourceWeightRow.domain_id == domain_id)
            ).all()
            return {r.source_id: round(float(r.trust_weight), 4) for r in rows}

    def list_source_records(self, domain_id: str | None = None) -> list[SourceTrustRecord]:
        with self.session_factory() as session:
            stmt = select(SourceWeightRow).order_by(SourceWeightRow.domain_id, SourceWeightRow.source_id)
            if domain_id:
                stmt = stmt.where(SourceWeightRow.domain_id == domain_id)
            rows = session.scalars(stmt).all()
            return [
                SourceTrustRecord(
                    domain_id=r.domain_id,
                    source_id=r.source_id,
                    display_name=r.display_name,
                    trust_weight=round(float(r.trust_weight), 4),
                    base_weight=round(float(r.base_weight), 4),
                    updated_at=r.updated_at,
                    delta_from_base=round(float(r.trust_weight) - float(r.base_weight), 4),
                )
                for r in rows
            ]

    def update_source_weight(
        self,
        domain_id: str,
        source_id: str,
        new_weight: float,
        display_name: str | None = None,
        base_weight: float | None = None,
    ) -> SourceTrustRecord:
        now = _utc_now_iso()
        with self.session_factory() as session:
            row = session.get(SourceWeightRow, (domain_id, source_id))
            if row is None:
                bw = base_weight if base_weight is not None else new_weight
                row = SourceWeightRow(
                    domain_id=domain_id,
                    source_id=source_id,
                    display_name=display_name or source_id.upper(),
                    trust_weight=round(new_weight, 4),
                    base_weight=round(bw, 4),
                    updated_at=now,
                )
                session.add(row)
            else:
                row.trust_weight = round(new_weight, 4)
                row.updated_at = now
            session.commit()
            return SourceTrustRecord(
                domain_id=row.domain_id,
                source_id=row.source_id,
                display_name=row.display_name,
                trust_weight=round(float(row.trust_weight), 4),
                base_weight=round(float(row.base_weight), 4),
                updated_at=row.updated_at,
                delta_from_base=round(float(row.trust_weight) - float(row.base_weight), 4),
            )

    def commit_proof_bundle(
        self,
        payload_builder: Callable[[str], ProofBundlePayload],
    ) -> ProofBundle:
        """Atomically read head hash, seal Proof Bundle, and persist in one serialized transaction."""
        with self.session_factory() as session:
            if self._is_sqlite:
                session.execute(text("BEGIN IMMEDIATE"))
            elif self._is_postgres:
                # Serialize concurrent proof-bundle appends across multi-worker / serverless instances
                session.execute(text("SELECT pg_advisory_xact_lock(84729104)"))
            latest = session.scalar(
                select(ProofBundleRow).order_by(ProofBundleRow.seq_id.desc()).limit(1)
            )
            prev_hash = latest.bundle_hash if latest is not None else GENESIS_HASH
            payload = payload_builder(prev_hash)
            sealed = seal_proof_bundle(payload)

            row = ProofBundleRow(
                decision_id=sealed.decision_id,
                domain_id=sealed.domain_id,
                domain_name=sealed.domain_name,
                policy_version=sealed.policy_version,
                scenario_label=sealed.scenario_label,
                verdict=sealed.verdict.value,
                confidence=sealed.confidence.composite_score,
                conflict_count=len(sealed.audit_report.conflicts),
                missing_count=len(sealed.audit_report.missing_fields),
                prev_hash=sealed.prev_hash,
                bundle_hash=sealed.bundle_hash,
                payload_json=sealed.model_dump(mode="json"),
                created_at=sealed.created_at,
            )
            session.add(row)
            session.commit()
            return sealed

    def get_bundle(self, decision_id: str) -> ProofBundle | None:
        with self.session_factory() as session:
            row = session.scalar(
                select(ProofBundleRow).where(ProofBundleRow.decision_id == decision_id)
            )
            if row is None:
                return None
            return ProofBundle.model_validate(row.payload_json)

    def list_bundles_chronological(self) -> list[ProofBundle]:
        with self.session_factory() as session:
            rows = session.scalars(
                select(ProofBundleRow).order_by(ProofBundleRow.seq_id.asc())
            ).all()
            return [ProofBundle.model_validate(r.payload_json) for r in rows]

    def list_bundle_summaries(self, limit: int = 50) -> list[ProofBundleSummary]:
        with self.session_factory() as session:
            rows = session.scalars(
                select(ProofBundleRow).order_by(ProofBundleRow.seq_id.desc()).limit(limit)
            ).all()
            return [
                ProofBundleSummary(
                    decision_id=r.decision_id,
                    created_at=r.created_at,
                    domain_id=r.domain_id,
                    domain_name=r.domain_name,
                    policy_version=r.policy_version,
                    scenario_label=r.scenario_label,
                    verdict=Verdict(r.verdict),
                    confidence_score=round(float(r.confidence), 4),
                    conflict_count=int(r.conflict_count),
                    missing_count=int(r.missing_count),
                    prev_hash=r.prev_hash,
                    bundle_hash=r.bundle_hash,
                )
                for r in rows
            ]

    def verify_chain(self) -> ChainVerificationResult:
        bundles = self.list_bundles_chronological()
        return verify_bundle_chain(bundles)

    def save_outcome_event(self, result: OutcomeAttributionResult) -> None:
        with self.session_factory() as session:
            row = OutcomeEventRow(
                event_id=result.event_id,
                decision_id=result.decision_id,
                domain_id=result.domain_id,
                actual_outcome=result.actual_outcome,
                mismatch=result.mismatch,
                root_cause=result.root_cause.value if result.root_cause else None,
                affected_source_id=result.implicated_source_id,
                old_weight=result.weight_delta.old_weight if result.weight_delta else None,
                new_weight=result.weight_delta.new_weight if result.weight_delta else None,
                weight_delta=result.weight_delta.delta if result.weight_delta else None,
                explanation=result.explanation,
                attribution_json=result.model_dump(mode="json"),
                created_at=result.created_at,
            )
            session.add(row)
            session.commit()

    def list_outcomes(self, decision_id: str | None = None) -> list[OutcomeAttributionResult]:
        with self.session_factory() as session:
            stmt = select(OutcomeEventRow).order_by(OutcomeEventRow.id.desc())
            if decision_id:
                stmt = stmt.where(OutcomeEventRow.decision_id == decision_id)
            rows = session.scalars(stmt).all()
            return [OutcomeAttributionResult.model_validate(r.attribution_json) for r in rows]

    def compute_historical_calibration(self, domain: DomainConfig) -> float:
        """Compute historical calibration adjustment H_cal, ignoring EXTERNAL_SHOCK events."""
        base_h = domain.confidence.baseline_h_cal
        with self.session_factory() as session:
            rows = session.scalars(
                select(OutcomeEventRow).where(OutcomeEventRow.domain_id == domain.domain_id)
            ).all()
        if not rows:
            return base_h

        adjustment = 0.0
        for r in rows:
            if r.root_cause == "EXTERNAL_SHOCK":
                continue  # zero-penalty protection
            if r.mismatch:
                adjustment -= 0.12
            else:
                adjustment += 0.04
        return round(min(1.0, max(-0.5, base_h + adjustment)), 4)

    def reset_all(self, domains: list[DomainConfig]) -> None:
        with self.session_factory() as session:
            session.execute(delete(OutcomeEventRow))
            session.execute(delete(ProofBundleRow))
            session.execute(delete(SourceWeightRow))
            session.commit()
        self.seed_domain_sources(domains)
