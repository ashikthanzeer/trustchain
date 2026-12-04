from pathlib import Path
from sqlalchemy import select

from app.db.database import ProofBundleRow, build_engine
from app.db.repository import TrustChainRepository
from app.engine.proof_bundle import GENESIS_HASH
from app.models import (
    ActiveModelMetadata,
    AuditReport,
    ConfidenceBreakdown,
    PolicyEvaluation,
    ProofBundlePayload,
    SerializedEvidenceGraph,
    Verdict,
)


def _dummy_payload(decision_id: str, prev_hash: str, verdict: Verdict = Verdict.APPROVE) -> ProofBundlePayload:
    return ProofBundlePayload(
        decision_id=decision_id,
        created_at="2026-12-01T12:00:00Z",
        domain_id="loan_underwriting_v1.2",
        domain_name="Loan Underwriting",
        policy_version="1.2",
        input_hashes={"bank_statement": "a" * 64},
        evidence_graph=SerializedEvidenceGraph(nodes=[], edges=[], is_dag=True),
        audit_report=AuditReport(evidence_coverage=1.0, verified_required_count=6, total_required_count=6),
        policy_evaluation=PolicyEvaluation(),
        confidence=ConfidenceBreakdown(
            composite_score=0.92,
            tau_risk=0.75,
            e_cov=1.0,
            s_rel=0.92,
            p_conf=0.0,
            h_cal=0.65,
            w_coverage=0.40,
            w_reliability=0.48,
            w_conflict=0.45,
            w_calibration=0.12,
            contrib_coverage=0.40,
            contrib_reliability=0.4416,
            contrib_conflict=0.0,
            contrib_calibration=0.078,
            escalated_by_threshold=False,
        ),
        verdict=verdict,
        verdict_summary="Clean approval",
        model_metadata=ActiveModelMetadata(
            provider="offline",
            extraction_model="deterministic-regex",
            semantic_model="deterministic-rules",
            badge_label="OFFLINE · DETERMINISTIC",
        ),
        prev_hash=prev_hash,
    )


def test_sequential_hash_chaining_and_tamper_detection(tmp_path: Path):
    db_url = f"sqlite:///{tmp_path / 'test_ledger.db'}"
    engine = build_engine(db_url)
    repo = TrustChainRepository(engine)

    b1 = repo.commit_proof_bundle(lambda ph: _dummy_payload("dec_001", ph))
    b2 = repo.commit_proof_bundle(lambda ph: _dummy_payload("dec_002", ph))

    assert b1.prev_hash == GENESIS_HASH
    assert b2.prev_hash == b1.bundle_hash
    assert len(b1.bundle_hash) == 64

    verify_ok = repo.verify_chain()
    assert verify_ok.valid is True
    assert verify_ok.checked_count == 2
    assert verify_ok.head_hash == b2.bundle_hash

    # Directly tamper with stored payload in SQLite without re-hashing
    with repo.session_factory() as session:
        row = session.scalar(select(ProofBundleRow).where(ProofBundleRow.decision_id == "dec_001"))
        mutated = dict(row.payload_json)
        mutated["verdict"] = "REJECT"
        row.payload_json = mutated
        session.commit()

    verify_tampered = repo.verify_chain()
    assert verify_tampered.valid is False
    assert verify_tampered.failed_decision_id == "dec_001"
