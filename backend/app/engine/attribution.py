from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from app.models import (
    ConflictRule,
    DomainConfig,
    OutcomeAttributionResult,
    OutcomeSubmission,
    PostMortemFact,
    ProofBundle,
    RootCauseCategory,
    Verdict,
)


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def is_outcome_mismatch(verdict: Verdict, actual_outcome: str, domain: DomainConfig) -> bool:
    normalized = actual_outcome.strip().upper()
    positives = {o.strip().upper() for o in domain.positive_outcomes}
    negatives = {o.strip().upper() for o in domain.negative_outcomes}

    if verdict == Verdict.APPROVE and normalized in negatives:
        return True
    if verdict == Verdict.REJECT and normalized in positives:
        return True
    return False


def _values_contradict(claimed: Any, verified: Any, rule: ConflictRule | None) -> bool:
    try:
        vc = float(claimed)
        vv = float(verified)
        diff = abs(vc - vv)
        if rule and rule.rule_type == "absolute_tolerance":
            return diff > rule.tolerance
        tol = rule.tolerance if rule else 0.10
        denom = max(abs(vc), abs(vv), 1e-9)
        return (diff / denom) > tol
    except (TypeError, ValueError):
        return str(claimed).strip().lower() != str(verified).strip().lower()


def _find_contradicted_evidence_node(
    bundle: ProofBundle,
    facts: list[PostMortemFact],
    domain: DomainConfig,
):
    rule_by_field = {r.field_name: r for r in domain.conflict_rules}
    evidence_nodes = [n for n in bundle.evidence_graph.nodes if n.node_type == "evidence"]

    for fact in facts:
        rule = rule_by_field.get(fact.field_name)
        matching_nodes = [n for n in evidence_nodes if n.field_name == fact.field_name]
        # Prefer checking lower-trust or non-primary sources first if multiple contradicted, else any mismatch
        contradicted = [
            n
            for n in matching_nodes
            if _values_contradict(n.normalized_value, fact.verified_value, rule)
        ]
        if contradicted:
            # Sort by largest numeric discrepancy or lowest base trust to pinpoint offending source
            return contradicted[0], fact
    return None, None


def attribute_outcome(
    bundle: ProofBundle,
    submission: OutcomeSubmission,
    domain: DomainConfig,
) -> OutcomeAttributionResult:
    event_id = f"out_{uuid.uuid4().hex[:10]}"
    now = _utc_now_iso()
    mismatch = is_outcome_mismatch(bundle.verdict, submission.actual_outcome, domain)

    if not mismatch:
        return OutcomeAttributionResult(
            event_id=event_id,
            decision_id=bundle.decision_id,
            domain_id=bundle.domain_id,
            original_verdict=bundle.verdict,
            actual_outcome=submission.actual_outcome,
            mismatch=False,
            root_cause=None,
            explanation=(
                f"Outcome '{submission.actual_outcome}' confirms original verdict "
                f"'{bundle.verdict.value}'. No error attributed and no negative penalty applied."
            ),
            created_at=now,
        )

    # Priority 1: Unforeseeable external shock -> zero source blame
    if submission.external_shock:
        reason = submission.external_shock_reason or submission.notes or "Unforeseeable post-decision external event"
        return OutcomeAttributionResult(
            event_id=event_id,
            decision_id=bundle.decision_id,
            domain_id=bundle.domain_id,
            original_verdict=bundle.verdict,
            actual_outcome=submission.actual_outcome,
            mismatch=True,
            root_cause=RootCauseCategory.EXTERNAL_SHOCK,
            explanation=(
                f"EXTERNAL_SHOCK attributed ({reason}). Zero source trust weights penalized "
                f"to prevent calibration corruption."
            ),
            created_at=now,
        )

    # Priority 2: Post-mortem facts directly contradict a source claim at decision time
    bad_node, bad_fact = _find_contradicted_evidence_node(bundle, submission.post_mortem_facts, domain)
    if bad_node is not None and bad_fact is not None:
        return OutcomeAttributionResult(
            event_id=event_id,
            decision_id=bundle.decision_id,
            domain_id=bundle.domain_id,
            original_verdict=bundle.verdict,
            actual_outcome=submission.actual_outcome,
            mismatch=True,
            root_cause=RootCauseCategory.DATA_SOURCE_ERROR,
            implicated_source_id=bad_node.source_id,
            implicated_node_id=bad_node.id,
            explanation=(
                f"DATA_SOURCE_ERROR attributed to '{bad_node.source_id}' (node {bad_node.id}): "
                f"claimed {bad_fact.field_name}={bad_node.normalized_value} at decision time, "
                f"contradicted by post-mortem verified value {bad_fact.verified_value}."
            ),
            created_at=now,
        )

    # Priority 3: Conflict existed in Proof Bundle yet was under-penalized / mishandled
    if bundle.audit_report.conflicts:
        first_conflict = bundle.audit_report.conflicts[0]
        return OutcomeAttributionResult(
            event_id=event_id,
            decision_id=bundle.decision_id,
            domain_id=bundle.domain_id,
            original_verdict=bundle.verdict,
            actual_outcome=submission.actual_outcome,
            mismatch=True,
            root_cause=RootCauseCategory.CONFLICT_MISHANDLING,
            implicated_conflict_id=first_conflict.conflict_id,
            explanation=(
                f"CONFLICT_MISHANDLING attributed: flagged conflict '{first_conflict.conflict_id}' "
                f"on '{first_conflict.field_or_topic}' was under-penalized and did not prevent "
                f"verdict '{bundle.verdict.value}'."
            ),
            created_at=now,
        )

    # Priority 4: All evidence verified, zero conflicts, all policies passed -> Policy Gap
    all_policies_passed = all(r.passed for r in bundle.policy_evaluation.results)
    if bundle.audit_report.evidence_coverage >= 1.0 and all_policies_passed:
        first_rule_id = (
            bundle.policy_evaluation.results[0].rule_id if bundle.policy_evaluation.results else None
        )
        return OutcomeAttributionResult(
            event_id=event_id,
            decision_id=bundle.decision_id,
            domain_id=bundle.domain_id,
            original_verdict=bundle.verdict,
            actual_outcome=submission.actual_outcome,
            mismatch=True,
            root_cause=RootCauseCategory.POLICY_GAP,
            implicated_policy_rule_id=first_rule_id,
            explanation=(
                f"POLICY_GAP attributed: 100% evidence coverage and all policy rules passed under "
                f"policy v{bundle.policy_version}, indicating thresholds were too permissive."
            ),
            created_at=now,
        )

    # Priority 5: Fallback -> Reasoning Failure
    return OutcomeAttributionResult(
        event_id=event_id,
        decision_id=bundle.decision_id,
        domain_id=bundle.domain_id,
        original_verdict=bundle.verdict,
        actual_outcome=submission.actual_outcome,
        mismatch=True,
        root_cause=RootCauseCategory.REASONING_FAILURE,
        explanation=(
            "REASONING_FAILURE attributed: decision synthesis diverged from available evidence "
            "without a single falsified source claim or external shock."
        ),
        created_at=now,
    )
