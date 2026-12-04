from app.config_loader import DomainRegistry
from app.engine.policy import evaluate_policies
from app.models import Verdict, VerificationStatus, VerifiedClaim


def _claim(field: str, val, source: str, status=VerificationStatus.VERIFIED, weight=0.95) -> VerifiedClaim:
    return VerifiedClaim(
        node_id=f"ev_{field}",
        field_name=field,
        raw_claim=f"{field}: {val}",
        normalized_value=val,
        source_id=source,
        timestamp="2026-12-01T00:00:00Z",
        verbatim_quote=f"{field}: {val}",
        verification_status=status,
        base_source_trust_weight=weight,
        effective_trust_weight=weight if status == VerificationStatus.VERIFIED else weight * 0.5,
    )


def test_hard_credit_score_floor_triggers_reject():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    claims = [
        _claim("monthly_income", 8000, "bank_statement"),
        _claim("credit_score", 560, "credit_bureau"),
        _claim("debt_to_income", 22.0, "credit_bureau"),
        _claim("kyc_id_proof", "VERIFIED_PASSPORT", "kyc_registry"),
        _claim("loan_amount", 15000, "application_form"),
    ]
    evaluation = evaluate_policies(claims, domain)
    assert evaluation.hard_override_verdict == Verdict.REJECT
    assert "POL_MIN_CREDIT_SCORE" in evaluation.violated_rule_ids


def test_unverified_extraction_cannot_pass_policy():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    claims = [
        _claim("monthly_income", 8000, "bank_statement"),
        _claim("credit_score", 760, "credit_bureau", status=VerificationStatus.UNVERIFIED_EXTRACTION),
        _claim("debt_to_income", 22.0, "credit_bureau"),
        _claim("kyc_id_proof", "VERIFIED_PASSPORT", "kyc_registry"),
        _claim("loan_amount", 15000, "application_form"),
    ]
    evaluation = evaluate_policies(claims, domain)
    assert evaluation.hard_override_verdict == Verdict.ESCALATE_TO_HUMAN
    assert "POL_MIN_CREDIT_SCORE" in evaluation.violated_rule_ids
