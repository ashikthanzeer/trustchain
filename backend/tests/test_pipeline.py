from pathlib import Path

from app.config_loader import DomainRegistry
from app.db.database import build_engine
from app.db.repository import TrustChainRepository
from app.engine.pipeline import TrustChainEngine
from app.llm.gateway import LLMGateway
from app.models import OutcomeSubmission, PostMortemFact, RootCauseCategory, Verdict
from fixtures.demo_scenarios import DEMO_SCENARIOS


def _make_engine(tmp_path: Path) -> TrustChainEngine:
    db_url = f"sqlite:///{tmp_path / 'pipeline_test.db'}"
    return TrustChainEngine(
        registry=DomainRegistry(),
        repository=TrustChainRepository(build_engine(db_url)),
        gateway=LLMGateway(offline_mode=True),
    )


def test_three_acts_and_vendor_domain(tmp_path: Path):
    engine = _make_engine(tmp_path)

    # Act 1 — Clean Approval
    act1 = DEMO_SCENARIOS["act1"]
    b1 = engine.evaluate_documents(act1["domain_id"], act1["documents"], act1["scenario_label"])
    assert b1.verdict == Verdict.APPROVE
    assert len(b1.audit_report.conflicts) == 0
    assert b1.audit_report.evidence_coverage == 1.0
    assert 0.88 <= b1.confidence.composite_score <= 0.95

    # Act 2 — Conflict & Missing Info
    act2 = DEMO_SCENARIOS["act2"]
    b2 = engine.evaluate_documents(act2["domain_id"], act2["documents"], act2["scenario_label"])
    assert b2.verdict == Verdict.ESCALATE_TO_HUMAN
    assert len(b2.audit_report.conflicts) >= 1
    assert "kyc_id_proof" in b2.audit_report.missing_fields
    assert b2.confidence.composite_score < 0.75
    assert b2.prev_hash == b1.bundle_hash

    # Act 3 — Closed-Loop Baseline -> Outcome Injection -> Recalibrated Re-Run
    act3 = DEMO_SCENARIOS["act3"]
    b3_base = engine.evaluate_documents(act3["domain_id"], act3["documents"], act3["scenario_label"])
    assert b3_base.verdict == Verdict.APPROVE
    base_conf = b3_base.confidence.composite_score

    attribution = engine.submit_outcome(
        OutcomeSubmission(
            decision_id=b3_base.decision_id,
            actual_outcome="LOAN_DEFAULTED",
            post_mortem_facts=[PostMortemFact(field_name="monthly_income", verified_value=3800)],
        )
    )
    assert attribution.mismatch is True
    assert attribution.root_cause == RootCauseCategory.DATA_SOURCE_ERROR
    assert attribution.implicated_source_id == "third_party_income_api"
    assert attribution.weight_delta is not None
    assert attribution.weight_delta.old_weight == 0.85
    assert attribution.weight_delta.new_weight == 0.73
    assert attribution.weight_delta.delta == -0.12

    act3_rerun = DEMO_SCENARIOS["act3_rerun"]
    b3_rerun = engine.evaluate_documents(
        act3_rerun["domain_id"], act3_rerun["documents"], act3_rerun["scenario_label"]
    )
    assert b3_rerun.confidence.composite_score < base_conf
    tp_node = next(
        n for n in b3_rerun.evidence_graph.nodes if n.source_id == "third_party_income_api"
    )
    assert tp_node.source_trust_weight == 0.73

    # External shock protection check: weights must remain identical
    weights_before = engine.repository.get_source_weights("loan_underwriting_v1.2")
    shock_res = engine.submit_outcome(
        OutcomeSubmission(
            decision_id=b1.decision_id,
            actual_outcome="LOAN_DEFAULTED",
            external_shock=True,
            external_shock_reason="Employer plant closure",
        )
    )
    assert shock_res.root_cause == RootCauseCategory.EXTERNAL_SHOCK
    assert shock_res.weight_delta is None
    assert engine.repository.get_source_weights("loan_underwriting_v1.2") == weights_before

    # Secondary Domain: Vendor Risk Approval v1.0
    v_clean = DEMO_SCENARIOS["vendor_clean"]
    bv = engine.evaluate_documents(v_clean["domain_id"], v_clean["documents"], v_clean["scenario_label"])
    assert bv.domain_id == "vendor_risk_v1.0"
    assert bv.verdict == Verdict.APPROVE

    # Full chain integrity
    verify = engine.repository.verify_chain()
    assert verify.valid is True
    assert verify.checked_count == 5
