from app.config_loader import DomainRegistry
from app.engine.auditor import run_pre_decision_audit
from app.engine.graph_builder import build_evidence_graph
from app.llm.gateway import LLMGateway
from app.models import EdgeType, Verdict, VerificationStatus, VerifiedClaim


def test_build_evidence_graph_preserves_dag_and_edges():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    gateway = LLMGateway(offline_mode=True)

    claims = [
        VerifiedClaim(
            node_id="ev_bank_1",
            field_name="monthly_income",
            raw_claim="Monthly Income: $6,400",
            normalized_value=6400,
            source_id="bank_statement",
            timestamp="2026-12-01T00:00:00Z",
            verbatim_quote="Net Monthly Payroll Deposit: $6,400.00",
            verification_status=VerificationStatus.VERIFIED,
            base_source_trust_weight=0.95,
            effective_trust_weight=0.95,
            topic="income",
        ),
        VerifiedClaim(
            node_id="ev_app_2",
            field_name="monthly_income",
            raw_claim="Monthly Income: $9,500",
            normalized_value=9500,
            source_id="application_form",
            timestamp="2026-12-01T00:00:00Z",
            verbatim_quote="Declared Monthly Income: $9,500",
            verification_status=VerificationStatus.VERIFIED,
            base_source_trust_weight=0.72,
            effective_trust_weight=0.72,
            topic="income",
        ),
    ]

    report, _ = run_pre_decision_audit(claims, [], domain, gateway)
    graph = build_evidence_graph(claims, report, domain, verdict=Verdict.ESCALATE_TO_HUMAN, confidence_score=0.55)

    assert graph.is_dag is True
    node_ids = {n.id for n in graph.nodes}
    assert "ev_bank_1" in node_ids
    assert "ev_app_2" in node_ids
    assert "missing_kyc_id_proof" in node_ids
    assert "decision_final" in node_ids

    edge_types = {e.edge_type for e in graph.edges}
    assert EdgeType.SUPPORTS in edge_types
    assert EdgeType.CONTRADICTS in edge_types
    assert EdgeType.DEPENDS_ON in edge_types

    bank_node = next(n for n in graph.nodes if n.id == "ev_bank_1")
    assert bank_node.status_color == "conflict"
    assert bank_node.source_trust_weight == 0.95
