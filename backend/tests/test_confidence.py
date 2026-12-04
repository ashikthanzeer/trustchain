from app.config_loader import DomainRegistry
from app.engine.auditor import run_pre_decision_audit
from app.engine.confidence import compute_confidence_and_verdict
from app.engine.policy import evaluate_policies
from app.llm.gateway import LLMGateway
from app.models import Verdict, VerificationStatus, VerifiedClaim


def _claim(node_id: str, field: str, val, source: str, weight: float) -> VerifiedClaim:
    return VerifiedClaim(
        node_id=node_id,
        field_name=field,
        raw_claim=f"{field}: {val}",
        normalized_value=val,
        source_id=source,
        timestamp="2026-12-01T00:00:00Z",
        verbatim_quote=f"{field}: {val}",
        verification_status=VerificationStatus.VERIFIED,
        base_source_trust_weight=weight,
        effective_trust_weight=weight,
    )


def test_clean_case_high_confidence_approve():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    claims = [
        _claim("e1", "monthly_income", 6400, "bank_statement", 0.95),
        _claim("e2", "credit_score", 748, "credit_bureau", 0.94),
        _claim("e3", "debt_to_income", 24.5, "credit_bureau", 0.94),
        _claim("e4", "employment_status", "Full-time active", "employer_letter", 0.88),
        _claim("e5", "kyc_id_proof", "VERIFIED_PASSPORT", "kyc_registry", 0.96),
        _claim("e6", "loan_amount", 18000, "application_form", 0.72),
    ]
    audit, _ = run_pre_decision_audit(claims, [], domain, LLMGateway(offline_mode=True))
    pol = evaluate_policies(claims, domain)
    conf, verdict, _ = compute_confidence_and_verdict(claims, audit, pol, domain)

    assert verdict == Verdict.APPROVE
    assert 0.89 <= conf.composite_score <= 0.95
    assert conf.contrib_conflict == 0.0
    assert conf.e_cov == 1.0


def test_conflict_and_missing_field_escalates():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    claims = [
        _claim("e1", "monthly_income", 6400, "bank_statement", 0.95),
        _claim("e2", "monthly_income", 9500, "application_form", 0.72),
        _claim("e3", "credit_score", 720, "credit_bureau", 0.94),
        _claim("e4", "debt_to_income", 28.0, "credit_bureau", 0.94),
        _claim("e5", "employment_status", "Full-time active", "employer_letter", 0.88),
        _claim("e6", "loan_amount", 22000, "application_form", 0.72),
    ]
    audit, _ = run_pre_decision_audit(claims, [], domain, LLMGateway(offline_mode=True))
    pol = evaluate_policies(claims, domain)
    conf, verdict, _ = compute_confidence_and_verdict(claims, audit, pol, domain)

    assert verdict == Verdict.ESCALATE_TO_HUMAN
    assert conf.composite_score < domain.confidence.tau_risk
    assert conf.contrib_conflict < 0.0
    assert conf.escalated_by_threshold is True
