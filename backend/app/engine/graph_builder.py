from __future__ import annotations

import networkx as nx

from app.models import (
    AuditReport,
    DomainConfig,
    EdgeType,
    GraphEdge,
    GraphNode,
    SerializedEvidenceGraph,
    Verdict,
    VerificationStatus,
    VerifiedClaim,
)


def _format_display_value(value: object, unit: str | None) -> str:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if unit == "USD":
            return f"${value:,.0f}" if float(value).is_integer() else f"${value:,.2f}"
        if unit == "%":
            return f"{value}%"
        if unit:
            return f"{value:,.0f} {unit}" if float(value).is_integer() else f"{value:,.2f} {unit}"
        return f"{value:,}"
    return str(value)


def build_evidence_graph(
    claims: list[VerifiedClaim],
    audit_report: AuditReport,
    domain: DomainConfig,
    verdict: Verdict | None = None,
    confidence_score: float | None = None,
) -> SerializedEvidenceGraph:
    """Build a NetworkX DAG and serialize deterministic React Flow nodes/edges."""
    dag = nx.DiGraph()
    field_map = domain.field_map()
    source_map = domain.source_map()

    conflicting_node_ids: set[str] = set()
    for conf in audit_report.conflicts:
        conflicting_node_ids.update(conf.node_ids)

    nodes: list[GraphNode] = []
    edges: list[GraphEdge] = []

    # ------------------------------------------------------------------
    # Tier 0: Evidence Nodes & Missing Required Field Nodes (x = 40)
    # ------------------------------------------------------------------
    tier0_index = 0
    y_step = 136

    for claim in claims:
        field_schema = field_map.get(claim.field_name)
        src_def = source_map.get(claim.source_id)
        display_source = src_def.display_name if src_def else claim.source_id.upper()
        field_label = field_schema.label if field_schema else claim.field_name
        formatted_val = _format_display_value(claim.normalized_value, field_schema.unit if field_schema else None)

        if claim.node_id in conflicting_node_ids:
            status_color = "conflict"
        elif claim.verification_status == VerificationStatus.UNVERIFIED_EXTRACTION:
            status_color = "warning"
        else:
            status_color = "verified"

        node = GraphNode(
            id=claim.node_id,
            node_type="evidence",
            label=f"{field_label}: {formatted_val}",
            field_name=claim.field_name,
            normalized_value=claim.normalized_value,
            claim=claim.raw_claim,
            source_id=claim.source_id,
            source_display_name=display_source,
            timestamp=claim.timestamp,
            source_trust_weight=claim.base_source_trust_weight,
            effective_trust_weight=claim.effective_trust_weight,
            verbatim_quote=claim.verbatim_quote,
            verification_status=claim.verification_status.value,
            status_color=status_color,
            tier=0,
            position={"x": 40.0, "y": float(40 + tier0_index * y_step)},
        )
        dag.add_node(node.id, node_type="evidence")
        nodes.append(node)
        tier0_index += 1

    for missing_field in audit_report.missing_fields:
        field_schema = field_map.get(missing_field)
        missing_id = f"missing_{missing_field}"
        label = f"MISSING: {missing_field.upper()}"
        node = GraphNode(
            id=missing_id,
            node_type="missing",
            label=label,
            field_name=missing_field,
            claim=f"Missing mandatory field: {field_schema.label if field_schema else missing_field}",
            status_color="missing",
            tier=0,
            position={"x": 40.0, "y": float(40 + tier0_index * y_step)},
        )
        dag.add_node(node.id, node_type="missing")
        nodes.append(node)
        tier0_index += 1

    # ------------------------------------------------------------------
    # Tier 1: Intermediate Criterion Nodes grouped by required field (x = 400)
    # ------------------------------------------------------------------
    active_fields = list(dict.fromkeys([c.field_name for c in claims] + audit_report.missing_fields))
    criterion_y_offset = max(40.0, ((tier0_index - len(active_fields)) * y_step) / 2.0 + 40.0)

    for idx, fname in enumerate(active_fields):
        field_schema = field_map.get(fname)
        crit_id = f"crit_{fname}"
        has_conflict = any(
            c.field_name == fname and c.node_id in conflicting_node_ids for c in claims
        )
        is_missing = fname in audit_report.missing_fields
        has_unverified_only = (
            not is_missing
            and not any(
                c.field_name == fname and c.verification_status == VerificationStatus.VERIFIED
                for c in claims
            )
        )

        if has_conflict:
            crit_color = "conflict"
        elif is_missing:
            crit_color = "missing"
        elif has_unverified_only:
            crit_color = "warning"
        else:
            crit_color = "verified"

        crit_node = GraphNode(
            id=crit_id,
            node_type="criterion",
            label=field_schema.label if field_schema else fname,
            field_name=fname,
            status_color=crit_color,
            tier=1,
            position={"x": 420.0, "y": float(criterion_y_offset + idx * 116)},
        )
        dag.add_node(crit_id, node_type="criterion")
        nodes.append(crit_node)

    # Connect evidence & missing nodes -> criterion nodes
    edge_counter = 0
    for claim in claims:
        crit_id = f"crit_{claim.field_name}"
        edge_type = (
            EdgeType.SUPPORTS
            if claim.verification_status == VerificationStatus.VERIFIED
            else EdgeType.DEPENDS_ON
        )
        edge_counter += 1
        dag.add_edge(claim.node_id, crit_id, edge_type=edge_type.value)
        edges.append(
            GraphEdge(
                id=f"edge_{edge_counter}",
                source=claim.node_id,
                target=crit_id,
                edge_type=edge_type,
                label=edge_type.value,
            )
        )

    for missing_field in audit_report.missing_fields:
        missing_id = f"missing_{missing_field}"
        crit_id = f"crit_{missing_field}"
        edge_counter += 1
        dag.add_edge(missing_id, crit_id, edge_type=EdgeType.DEPENDS_ON.value)
        edges.append(
            GraphEdge(
                id=f"edge_{edge_counter}",
                source=missing_id,
                target=crit_id,
                edge_type=EdgeType.DEPENDS_ON,
                label="MISSING_DEP",
            )
        )

    # Add directed CONTRADICTS edges in deterministic node order to preserve DAG acyclicity
    node_order = {n.id: idx for idx, n in enumerate(nodes)}
    for conf in audit_report.conflicts:
        if len(conf.node_ids) < 2:
            continue
        u, v = conf.node_ids[0], conf.node_ids[1]
        if u not in node_order or v not in node_order:
            continue
        if node_order[u] > node_order[v]:
            u, v = v, u
        edge_counter += 1
        dag.add_edge(u, v, edge_type=EdgeType.CONTRADICTS.value)
        edges.append(
            GraphEdge(
                id=f"edge_conflict_{conf.conflict_id}",
                source=u,
                target=v,
                edge_type=EdgeType.CONTRADICTS,
                label="CONFLICT",
                severity=conf.severity,
                explanation=conf.explanation,
            )
        )

    # ------------------------------------------------------------------
    # Tier 2: Final Decision Node (x = 760)
    # ------------------------------------------------------------------
    decision_y = max(120.0, ((max(tier0_index, 1) - 1) * y_step) / 2.0 + 40.0)
    if verdict == Verdict.APPROVE:
        dec_color = "verified"
    elif verdict == Verdict.REJECT:
        dec_color = "conflict"
    elif verdict == Verdict.ESCALATE_TO_HUMAN:
        dec_color = "warning"
    else:
        dec_color = "neutral"

    dec_label = verdict.value if verdict else "PENDING_DECISION"
    if confidence_score is not None:
        dec_label = f"{dec_label} ({confidence_score * 100:.1f}%)"

    decision_node = GraphNode(
        id="decision_final",
        node_type="decision",
        label=dec_label,
        claim=f"Domain: {domain.name} v{domain.version}",
        status_color=dec_color,
        tier=2,
        position={"x": 760.0, "y": float(decision_y)},
    )
    dag.add_node(decision_node.id, node_type="decision")
    nodes.append(decision_node)

    for fname in active_fields:
        crit_id = f"crit_{fname}"
        edge_counter += 1
        dag.add_edge(crit_id, decision_node.id, edge_type=EdgeType.DEPENDS_ON.value)
        edges.append(
            GraphEdge(
                id=f"edge_{edge_counter}",
                source=crit_id,
                target=decision_node.id,
                edge_type=EdgeType.DEPENDS_ON,
                label="FEEDS",
            )
        )

    is_dag = nx.is_directed_acyclic_graph(dag)
    if not is_dag:
        raise RuntimeError("Evidence Graph invariant violated: graph contains a cycle")

    return SerializedEvidenceGraph(nodes=nodes, edges=edges, is_dag=is_dag)
