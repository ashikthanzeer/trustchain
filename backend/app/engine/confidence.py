from __future__ import annotations

from app.models import (
    AuditReport,
    ConfidenceBreakdown,
    ConflictSeverity,
    DomainConfig,
    PolicyEvaluation,
    Verdict,
    VerifiedClaim,
)


def compute_confidence_and_verdict(
    claims: list[VerifiedClaim],
    audit_report: AuditReport,
    policy_eval: PolicyEvaluation,
    domain: DomainConfig,
    historical_calibration: float | None = None,
) -> tuple[ConfidenceBreakdown, Verdict, str]:
    weights = domain.confidence
    field_map = domain.field_map()

    e_cov = round(audit_report.evidence_coverage, 4)

    # Weighted average of effective calibrated source trust weights (critical fields weighted 1.5x)
    if claims:
        weighted_sum = 0.0
        total_factor = 0.0
        for c in claims:
            f_schema = field_map.get(c.field_name)
            factor = 1.5 if (f_schema and f_schema.critical) else 1.0
            weighted_sum += c.effective_trust_weight * factor
            total_factor += factor
        s_rel = round(weighted_sum / total_factor, 4) if total_factor > 0 else 0.0
    else:
        s_rel = 0.0

    raw_penalty = sum(c.penalty_value for c in audit_report.conflicts)
    p_conf = round(min(1.0, raw_penalty), 4)

    h_cal = round(
        historical_calibration if historical_calibration is not None else weights.baseline_h_cal,
        4,
    )

    contrib_coverage = round(weights.w_coverage * e_cov, 4)
    contrib_reliability = round(weights.w_reliability * s_rel, 4)
    contrib_conflict = round(-weights.w_conflict * p_conf, 4)
    contrib_calibration = round(weights.w_calibration * h_cal, 4)

    raw_composite = contrib_coverage + contrib_reliability + contrib_conflict + contrib_calibration
    composite_score = round(min(1.0, max(0.0, raw_composite)), 4)

    escalation_reasons: list[str] = []
    escalated_by_threshold = composite_score < weights.tau_risk
    if escalated_by_threshold:
        escalation_reasons.append(
            f"Composite confidence {composite_score * 100:.1f}% is below risk threshold {weights.tau_risk * 100:.1f}%."
        )

    critical_or_high_conflicts = [
        c
        for c in audit_report.conflicts
        if c.severity in {ConflictSeverity.CRITICAL, ConflictSeverity.HIGH}
    ]
    if critical_or_high_conflicts:
        escalation_reasons.append(
            f"{len(critical_or_high_conflicts)} unresolved high/critical conflict(s) detected."
        )

    if audit_report.missing_critical_fields:
        escalation_reasons.append(
            f"Missing critical prerequisite field(s): {', '.join(audit_report.missing_critical_fields)}."
        )

    if policy_eval.hard_override_verdict == Verdict.ESCALATE_TO_HUMAN:
        escalation_reasons.append(
            f"Policy escalation rule(s) triggered: {', '.join(policy_eval.violated_rule_ids)}."
        )

    # Final verdict resolution
    if policy_eval.hard_override_verdict == Verdict.REJECT:
        verdict = Verdict.REJECT
        summary = (
            f"Deterministic hard policy override: REJECT due to violated rule(s) "
            f"{', '.join(policy_eval.violated_rule_ids)}."
        )
    elif escalation_reasons:
        verdict = Verdict.ESCALATE_TO_HUMAN
        summary = " ".join(escalation_reasons)
    else:
        verdict = Verdict.APPROVE
        summary = (
            f"All {len(policy_eval.results)} policy rules satisfied with 0 conflicts "
            f"and {composite_score * 100:.1f}% decomposed confidence."
        )

    breakdown = ConfidenceBreakdown(
        composite_score=composite_score,
        tau_risk=weights.tau_risk,
        e_cov=e_cov,
        s_rel=s_rel,
        p_conf=p_conf,
        h_cal=h_cal,
        w_coverage=weights.w_coverage,
        w_reliability=weights.w_reliability,
        w_conflict=weights.w_conflict,
        w_calibration=weights.w_calibration,
        contrib_coverage=contrib_coverage,
        contrib_reliability=contrib_reliability,
        contrib_conflict=contrib_conflict,
        contrib_calibration=contrib_calibration,
        escalated_by_threshold=escalated_by_threshold,
        escalation_reasons=escalation_reasons,
    )
    return breakdown, verdict, summary
