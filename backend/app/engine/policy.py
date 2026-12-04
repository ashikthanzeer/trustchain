from __future__ import annotations

from typing import Any

from app.models import (
    DomainConfig,
    PolicyAction,
    PolicyCheckResult,
    PolicyEvaluation,
    PolicyOperator,
    PolicyRule,
    Verdict,
    VerificationStatus,
    VerifiedClaim,
)


def _best_verified_claim(field_name: str, claims: list[VerifiedClaim]) -> VerifiedClaim | None:
    verified = [
        c
        for c in claims
        if c.field_name == field_name and c.verification_status == VerificationStatus.VERIFIED
    ]
    if not verified:
        return None
    return max(verified, key=lambda c: c.effective_trust_weight)


def _evaluate_rule(rule: PolicyRule, claims: list[VerifiedClaim]) -> PolicyCheckResult:
    primary = _best_verified_claim(rule.field_name, claims)
    has_unverified = any(
        c.field_name == rule.field_name and c.verification_status == VerificationStatus.UNVERIFIED_EXTRACTION
        for c in claims
    )

    if rule.operator == PolicyOperator.MUST_BE_VERIFIED:
        if primary is not None:
            return PolicyCheckResult(
                rule_id=rule.rule_id,
                description=rule.description,
                passed=True,
                action_on_fail=rule.action_on_fail,
                observed_value=primary.normalized_value,
                reason=f"Verified via {primary.source_id}",
            )
        reason = (
            f"Only unverified extraction found for '{rule.field_name}'; cannot pass policy."
            if has_unverified
            else f"Missing verified evidence for required field '{rule.field_name}'."
        )
        return PolicyCheckResult(
            rule_id=rule.rule_id,
            description=rule.description,
            passed=False,
            action_on_fail=PolicyAction.ESCALATE_TO_HUMAN,
            observed_value=None,
            reason=reason,
        )

    if primary is None:
        reason = (
            f"Unverified extraction for '{rule.field_name}' cannot satisfy deterministic rule '{rule.rule_id}'."
            if has_unverified
            else f"Prerequisite field '{rule.field_name}' is missing."
        )
        return PolicyCheckResult(
            rule_id=rule.rule_id,
            description=rule.description,
            passed=False,
            action_on_fail=PolicyAction.ESCALATE_TO_HUMAN,
            observed_value=None,
            reason=reason,
        )

    val: Any = primary.normalized_value
    passed = False
    reason = ""

    if rule.operator == PolicyOperator.MIN:
        passed = float(val) >= float(rule.threshold)
        reason = f"{val} >= {rule.threshold}" if passed else f"{val} < minimum {rule.threshold}"
    elif rule.operator == PolicyOperator.MAX:
        passed = float(val) <= float(rule.threshold)
        reason = f"{val} <= {rule.threshold}" if passed else f"{val} > maximum {rule.threshold}"
    elif rule.operator == PolicyOperator.EQUALS:
        passed = str(val).strip().lower() == str(rule.threshold).strip().lower()
        reason = f"Matches expected '{rule.threshold}'" if passed else f"Observed '{val}' != '{rule.threshold}'"
    elif rule.operator == PolicyOperator.IN:
        allowed = [str(x).strip().lower() for x in (rule.threshold or [])]
        passed = str(val).strip().lower() in allowed
        reason = f"'{val}' in allowed set" if passed else f"'{val}' not in {rule.threshold}"
    elif rule.operator == PolicyOperator.NOT_IN:
        disallowed = [str(x).strip().lower() for x in (rule.threshold or [])]
        passed = str(val).strip().lower() not in disallowed
        reason = f"'{val}' not disallowed" if passed else f"'{val}' in disallowed set"
    elif rule.operator == PolicyOperator.RATIO_MAX:
        secondary = _best_verified_claim(rule.secondary_field or "", claims)
        if secondary is None or float(secondary.normalized_value) <= 0:
            return PolicyCheckResult(
                rule_id=rule.rule_id,
                description=rule.description,
                passed=False,
                action_on_fail=PolicyAction.ESCALATE_TO_HUMAN,
                observed_value=None,
                reason=f"Missing or non-positive secondary field '{rule.secondary_field}'.",
            )
        ratio = round(float(val) / float(secondary.normalized_value), 2)
        passed = ratio <= float(rule.threshold)
        reason = (
            f"Ratio {ratio}x <= {rule.threshold}x"
            if passed
            else f"Ratio {ratio}x exceeds maximum {rule.threshold}x"
        )
        val = ratio

    return PolicyCheckResult(
        rule_id=rule.rule_id,
        description=rule.description,
        passed=passed,
        action_on_fail=rule.action_on_fail,
        observed_value=val,
        reason=reason,
    )


def evaluate_policies(claims: list[VerifiedClaim], domain: DomainConfig) -> PolicyEvaluation:
    results: list[PolicyCheckResult] = []
    violated: list[str] = []
    override: Verdict | None = None

    for rule in domain.policy_rules:
        res = _evaluate_rule(rule, claims)
        results.append(res)
        if not res.passed:
            violated.append(res.rule_id)
            if res.action_on_fail == PolicyAction.REJECT:
                override = Verdict.REJECT
            elif override != Verdict.REJECT:
                override = Verdict.ESCALATE_TO_HUMAN

    return PolicyEvaluation(
        results=results,
        hard_override_verdict=override,
        violated_rule_ids=violated,
    )
