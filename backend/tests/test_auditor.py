from app.config_loader import DomainRegistry
from app.engine.auditor import run_pre_decision_audit
from app.llm.gateway import LLMGateway
from app.models import ConflictTier, VerificationStatus, VerifiedClaim


def _claim(
    node_id: str,
    field_name: str,
    value,
    source_id: str,
    status: VerificationStatus = VerificationStatus.VERIFIED,
    topic: str | None = None,
) -> VerifiedClaim:
    return VerifiedClaim(
        node_id=node_id,
        field_name=field_name,
        raw_claim=f"{field_name}: {value}",
        normalized_value=value,
        source_id=source_id,
        timestamp="2026-12-01T00:00:00Z",
        verbatim_quote=f"{field_name}: {value}",
        verification_status=status,
        base_source_trust_weight=0.90,
        effective_trust_weight=0.90,
        topic=topic,
    )


def test_tier1_conflict_exceeding_tolerance_and_missing_kyc():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    gateway = LLMGateway(offline_mode=True)

    claims = [
        _claim("ev1", "monthly_income", 9500, "application_form"),
        _claim("ev2", "monthly_income", 6400, "bank_statement"),
        _claim("ev3", "credit_score", 720, "credit_bureau"),
        _claim("ev4", "debt_to_income", 28.0, "credit_bureau"),
        _claim("ev5", "employment_status", "Full-time at Acme Corp", "employer_letter", topic="employment_status"),
        _claim("ev6", "loan_amount", 20000, "application_form"),
        # kyc_id_proof intentionally omitted
    ]

    report, _ = run_pre_decision_audit(claims, [], domain, gateway)
    assert len(report.conflicts) == 1
    assert report.conflicts[0].tier == ConflictTier.TIER_1_DETERMINISTIC
    assert report.conflicts[0].field_or_topic == "monthly_income"
    assert "kyc_id_proof" in report.missing_fields
    assert "kyc_id_proof" in report.missing_critical_fields
    assert report.evidence_coverage == round(5 / 6, 4)


def test_tier1_within_tolerance_produces_zero_conflicts():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    gateway = LLMGateway(offline_mode=True)

    claims = [
        _claim("ev1", "monthly_income", 6400, "bank_statement"),
        _claim("ev2", "monthly_income", 6450, "application_form"),
    ]
    report, _ = run_pre_decision_audit(claims, [], domain, gateway)
    assert len(report.conflicts) == 0


def test_tier2_batched_semantic_contradiction_and_single_claim_skip():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    calls: list[str] = []

    class TrackingGateway(LLMGateway):
        def check_semantic_contradictions(self, topic, topic_claims):
            calls.append(topic)
            return super().check_semantic_contradictions(topic, topic_claims)

    gw = TrackingGateway(offline_mode=True)

    # Single claim on employment_status should skip semantic check
    single = [_claim("ev1", "employment_status", "Full-time at Acme Corp", "employer_letter", topic="employment_status")]
    run_pre_decision_audit(single, [], domain, gw)
    assert calls == []

    # Two distinct sources contradicting semantically should invoke once
    conflicting = [
        _claim("ev1", "employment_status", "Employed full-time at Acme Corp for 4 years", "application_form", topic="employment_status"),
        _claim("ev2", "employment_status", "Position terminated last month", "employer_letter", topic="employment_status"),
    ]
    report, _ = run_pre_decision_audit(conflicting, [], domain, gw)
    assert calls == ["employment_status"]
    assert len(report.conflicts) == 1
    assert report.conflicts[0].tier == ConflictTier.TIER_2_SEMANTIC
