from app.config_loader import DomainRegistry
from app.engine.attribution import attribute_outcome
from app.engine.calibration import compute_damped_ewma_penalty
from app.engine.proof_bundle import GENESIS_HASH, seal_proof_bundle
from app.models import (
    ActiveModelMetadata,
    AuditReport,
    ConfidenceBreakdown,
    ConflictFinding,
    ConflictSeverity,
    ConflictTier,
    GraphNode,
    OutcomeSubmission,
    PolicyAction,
    PolicyCheckResult,
    PolicyEvaluation,
    PostMortemFact,
    ProofBundle,
    ProofBundlePayload,
    RootCauseCategory,
    SerializedEvidenceGraph,
    Verdict,
)


def _make_bundle(
    conflicts=None,
    coverage=1.0,
    policy_passed=True,
) -> ProofBundle:
    nodes = [
        GraphNode(
            id="ev_3p_income_1",
            node_type="evidence",
            label="Monthly Income: $7,500",
            field_name="monthly_income",
            normalized_value=7500,
            source_id="third_party_income_api",
            source_display_name="3P_INCOME_API",
            source_trust_weight=0.85,
            effective_trust_weight=0.85,
            verification_status="VERIFIED",
            status_color="verified",
        )
    ]
    payload = ProofBundlePayload(
        decision_id="dec_act3",
        created_at="2026-12-01T12:00:00Z",
        domain_id="loan_underwriting_v1.2",
        domain_name="Loan Underwriting",
        policy_version="1.2",
        input_hashes={"third_party_income_api": "b" * 64},
        evidence_graph=SerializedEvidenceGraph(nodes=nodes, edges=[], is_dag=True),
        audit_report=AuditReport(
            conflicts=conflicts or [],
            evidence_coverage=coverage,
            verified_required_count=6 if coverage == 1.0 else 5,
            total_required_count=6,
        ),
        policy_evaluation=PolicyEvaluation(
            results=[
                PolicyCheckResult(
                    rule_id="POL_MIN_CREDIT_SCORE",
                    description="Credit >= 620",
                    passed=policy_passed,
                    action_on_fail=PolicyAction.REJECT,
                    observed_value=710,
                    reason="ok",
                )
            ]
        ),
        confidence=ConfidenceBreakdown(
            composite_score=0.90,
            tau_risk=0.75,
            e_cov=coverage,
            s_rel=0.89,
            p_conf=0.0,
            h_cal=0.65,
            w_coverage=0.40,
            w_reliability=0.48,
            w_conflict=0.45,
            w_calibration=0.12,
            contrib_coverage=0.40,
            contrib_reliability=0.4272,
            contrib_conflict=0.0,
            contrib_calibration=0.078,
            escalated_by_threshold=False,
        ),
        verdict=Verdict.APPROVE,
        verdict_summary="Approved",
        model_metadata=ActiveModelMetadata(
            provider="offline",
            extraction_model="deterministic-regex",
            semantic_model="deterministic-rules",
            badge_label="OFFLINE · DETERMINISTIC",
        ),
        prev_hash=GENESIS_HASH,
    )
    return seal_proof_bundle(payload)


def test_data_source_error_and_capped_ewma_penalty():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    bundle = _make_bundle()

    sub = OutcomeSubmission(
        decision_id=bundle.decision_id,
        actual_outcome="LOAN_DEFAULTED",
        post_mortem_facts=[PostMortemFact(field_name="monthly_income", verified_value=3800)],
    )
    res = attribute_outcome(bundle, sub, domain)
    assert res.mismatch is True
    assert res.root_cause == RootCauseCategory.DATA_SOURCE_ERROR
    assert res.implicated_source_id == "third_party_income_api"
    assert res.implicated_node_id == "ev_3p_income_1"

    delta = compute_damped_ewma_penalty(
        source_id="third_party_income_api",
        source_display_name="3P_INCOME_API",
        current_weight=0.85,
        config=domain.calibration,
    )
    # raw EWMA drop = 0.25 * (0.85 - 0.0) = 0.2125 -> capped at delta_max = 0.12 -> 0.73
    assert delta.raw_ewma_drop == 0.2125
    assert delta.capped is True
    assert delta.old_weight == 0.85
    assert delta.new_weight == 0.73
    assert delta.delta == -0.12


def test_ewma_clamps_at_s_min():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    delta = compute_damped_ewma_penalty("src", "SRC", current_weight=0.14, config=domain.calibration)
    # 0.25 * 0.14 = 0.035 -> 0.14 - 0.035 = 0.105 >= 0.10
    assert delta.new_weight == 0.105
    delta_floor = compute_damped_ewma_penalty("src", "SRC", current_weight=0.11, config=domain.calibration)
    # 0.25 * 0.11 = 0.0275 -> 0.11 - 0.0275 = 0.0825 -> clamped to 0.10
    assert delta_floor.new_weight == 0.10


def test_external_shock_zero_blame():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    bundle = _make_bundle()
    sub = OutcomeSubmission(
        decision_id=bundle.decision_id,
        actual_outcome="LOAN_DEFAULTED",
        external_shock=True,
        external_shock_reason="Sudden employer plant closure 4 months post-origination",
    )
    res = attribute_outcome(bundle, sub, domain)
    assert res.mismatch is True
    assert res.root_cause == RootCauseCategory.EXTERNAL_SHOCK
    assert res.implicated_source_id is None
    assert res.weight_delta is None


def test_conflict_mishandling_policy_gap_and_reasoning_failure():
    domain = DomainRegistry().get("loan_underwriting_v1.2")

    # Conflict mishandling
    conf = ConflictFinding(
        conflict_id="conf_t1_1",
        tier=ConflictTier.TIER_1_DETERMINISTIC,
        field_or_topic="monthly_income",
        node_ids=["ev_1", "ev_2"],
        source_ids=["bank_statement", "application_form"],
        severity=ConflictSeverity.MEDIUM,
        penalty_value=0.35,
        explanation="Variance",
    )
    b_conf = _make_bundle(conflicts=[conf])
    r_conf = attribute_outcome(
        b_conf, OutcomeSubmission(decision_id=b_conf.decision_id, actual_outcome="LOAN_DEFAULTED"), domain
    )
    assert r_conf.root_cause == RootCauseCategory.CONFLICT_MISHANDLING
    assert r_conf.implicated_conflict_id == "conf_t1_1"

    # Policy gap
    b_pol = _make_bundle(conflicts=[], coverage=1.0, policy_passed=True)
    r_pol = attribute_outcome(
        b_pol, OutcomeSubmission(decision_id=b_pol.decision_id, actual_outcome="LOAN_DEFAULTED"), domain
    )
    assert r_pol.root_cause == RootCauseCategory.POLICY_GAP

    # Reasoning failure (incomplete coverage / non-policy-gap fallback)
    b_reason = _make_bundle(conflicts=[], coverage=0.83, policy_passed=False)
    r_reason = attribute_outcome(
        b_reason, OutcomeSubmission(decision_id=b_reason.decision_id, actual_outcome="LOAN_DEFAULTED"), domain
    )
    assert r_reason.root_cause == RootCauseCategory.REASONING_FAILURE

    # Confirmed positive outcome
    r_ok = attribute_outcome(
        b_pol, OutcomeSubmission(decision_id=b_pol.decision_id, actual_outcome="LOAN_REPAID"), domain
    )
    assert r_ok.mismatch is False
    assert r_ok.root_cause is None
