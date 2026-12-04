from __future__ import annotations

from collections import defaultdict
from itertools import combinations

from app.llm.gateway import LLMGateway
from app.models import (
    ActiveModelMetadata,
    AuditReport,
    ConflictFinding,
    ConflictRule,
    ConflictSeverity,
    ConflictTier,
    DomainConfig,
    VerificationStatus,
    VerifiedClaim,
)

SEVERITY_PENALTIES: dict[ConflictSeverity, float] = {
    ConflictSeverity.LOW: 0.20,
    ConflictSeverity.MEDIUM: 0.35,
    ConflictSeverity.HIGH: 0.60,
    ConflictSeverity.CRITICAL: 0.85,
}


def _evaluate_tier1_pair(
    a: VerifiedClaim,
    b: VerifiedClaim,
    rule: ConflictRule,
) -> tuple[bool, float | None, str]:
    if rule.rule_type in {"relative_tolerance", "absolute_tolerance"}:
        try:
            va = float(a.normalized_value)
            vb = float(b.normalized_value)
        except (TypeError, ValueError):
            return False, None, ""

        diff = abs(va - vb)
        if rule.rule_type == "relative_tolerance":
            denom = max(abs(va), abs(vb), 1e-9)
            ratio = diff / denom
            if ratio > rule.tolerance:
                pct = round(ratio * 100, 1)
                tol_pct = round(rule.tolerance * 100, 1)
                msg = (
                    f"{a.source_id} reports {rule.field_name}={a.normalized_value} vs. "
                    f"{b.source_id} reports {b.normalized_value} ({pct}% variance > {tol_pct}% tolerance)."
                )
                return True, round(ratio, 4), msg
            return False, round(ratio, 4), ""
        else:
            if diff > rule.tolerance:
                msg = (
                    f"{a.source_id} reports {rule.field_name}={a.normalized_value} vs. "
                    f"{b.source_id} reports {b.normalized_value} (delta {round(diff, 2)} > {rule.tolerance} tolerance)."
                )
                return True, round(diff, 4), msg
            return False, round(diff, 4), ""

    # exact_match
    sa = str(a.normalized_value).strip().lower()
    sb = str(b.normalized_value).strip().lower()
    if sa != sb:
        msg = (
            f"{a.source_id} reports {rule.field_name}='{a.normalized_value}' vs. "
            f"{b.source_id} reports '{b.normalized_value}' (exact match required)."
        )
        return True, 1.0, msg
    return False, 0.0, ""


def run_pre_decision_audit(
    claims: list[VerifiedClaim],
    extraction_warnings: list[str],
    domain: DomainConfig,
    gateway: LLMGateway,
    initial_model_meta: ActiveModelMetadata | None = None,
) -> tuple[AuditReport, ActiveModelMetadata]:
    conflicts: list[ConflictFinding] = []
    model_meta = initial_model_meta or gateway.current_status_metadata()
    conflict_counter = 0

    # ------------------------------------------------------------------
    # Tier 1: Deterministic field/numeric conflict rules across sources
    # ------------------------------------------------------------------
    claims_by_field: dict[str, list[VerifiedClaim]] = defaultdict(list)
    for c in claims:
        claims_by_field[c.field_name].append(c)

    flagged_pairs: set[tuple[str, str]] = set()
    for rule in domain.conflict_rules:
        field_claims = claims_by_field.get(rule.field_name, [])
        if len(field_claims) < 2:
            continue
        for c1, c2 in combinations(field_claims, 2):
            if c1.source_id == c2.source_id:
                continue
            is_conflict, ratio, explanation = _evaluate_tier1_pair(c1, c2, rule)
            if is_conflict:
                conflict_counter += 1
                pair_key = tuple(sorted((c1.node_id, c2.node_id)))
                flagged_pairs.add(pair_key)
                conflicts.append(
                    ConflictFinding(
                        conflict_id=f"conf_t1_{conflict_counter}",
                        tier=ConflictTier.TIER_1_DETERMINISTIC,
                        field_or_topic=rule.field_name,
                        node_ids=[c1.node_id, c2.node_id],
                        source_ids=[c1.source_id, c2.source_id],
                        severity=rule.severity,
                        penalty_value=SEVERITY_PENALTIES[rule.severity],
                        explanation=explanation,
                        discrepancy_ratio=ratio,
                    )
                )

    # ------------------------------------------------------------------
    # Tier 2: Targeted topic-grouped semantic contradiction checks
    # ------------------------------------------------------------------
    claims_by_topic: dict[str, list[VerifiedClaim]] = defaultdict(list)
    for c in claims:
        if c.topic and c.topic in domain.semantic_topics:
            claims_by_topic[c.topic].append(c)

    node_map = {c.node_id: c for c in claims}
    for topic in domain.semantic_topics:
        topic_claims = claims_by_topic.get(topic, [])
        distinct_sources = {c.source_id for c in topic_claims}
        if len(topic_claims) < 2 or len(distinct_sources) < 2:
            continue

        raw_findings, sem_meta = gateway.check_semantic_contradictions(topic, topic_claims)
        model_meta = sem_meta
        for finding in raw_findings:
            nids = [nid for nid in finding.get("node_ids", []) if nid in node_map]
            if len(nids) < 2:
                continue
            pair_key = tuple(sorted((nids[0], nids[1])))
            if pair_key in flagged_pairs:
                continue
            flagged_pairs.add(pair_key)

            sev_str = str(finding.get("severity", "high")).lower()
            try:
                severity = ConflictSeverity(sev_str)
            except ValueError:
                severity = ConflictSeverity.HIGH

            conflict_counter += 1
            conflicts.append(
                ConflictFinding(
                    conflict_id=f"conf_t2_{conflict_counter}",
                    tier=ConflictTier.TIER_2_SEMANTIC,
                    field_or_topic=topic,
                    node_ids=nids[:2],
                    source_ids=[node_map[nids[0]].source_id, node_map[nids[1]].source_id],
                    severity=severity,
                    penalty_value=SEVERITY_PENALTIES[severity],
                    explanation=str(finding.get("explanation", f"Semantic contradiction on topic '{topic}'")),
                )
            )

    # ------------------------------------------------------------------
    # Missing Information Detector against Domain Decision Schema
    # ------------------------------------------------------------------
    verified_fields = {
        c.field_name for c in claims if c.verification_status == VerificationStatus.VERIFIED
    }
    required_fields = [f for f in domain.fields if f.required]
    missing_fields = [f.name for f in required_fields if f.name not in verified_fields]
    missing_critical_fields = [
        f.name for f in required_fields if f.critical and f.name not in verified_fields
    ]

    total_required = len(required_fields)
    verified_required = total_required - len(missing_fields)
    evidence_coverage = round(verified_required / total_required, 4) if total_required > 0 else 1.0

    report = AuditReport(
        conflicts=conflicts,
        missing_fields=missing_fields,
        missing_critical_fields=missing_critical_fields,
        extraction_warnings=list(extraction_warnings),
        evidence_coverage=evidence_coverage,
        verified_required_count=verified_required,
        total_required_count=total_required,
    )
    return report, model_meta
