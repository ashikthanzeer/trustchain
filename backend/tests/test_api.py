from pathlib import Path

from fastapi.testclient import TestClient

from app.llm.gateway import LLMGateway
from app.main import create_app
from tests.test_ingestion import _make_minimal_pdf


def _make_client(tmp_path: Path) -> TestClient:
    db_url = f"sqlite:///{tmp_path / 'api_test.db'}"
    app = create_app(database_url=db_url, gateway=LLMGateway(offline_mode=True))
    return TestClient(app)


def test_api_end_to_end_contracts(tmp_path: Path):
    client = _make_client(tmp_path)

    # Health & Domains
    r_health = client.get("/api/v1/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_domains = client.get("/api/v1/domains")
    assert r_domains.status_code == 200
    domain_ids = {d["domain_id"] for d in r_domains.json()}
    assert {"loan_underwriting_v1.2", "vendor_risk_v1.0"}.issubset(domain_ids)

    # Run Act 1 and export JSON Proof Bundle
    r_act1 = client.post("/api/v1/demos/act1")
    assert r_act1.status_code == 200
    b1 = r_act1.json()
    assert b1["verdict"] == "APPROVE"

    r_export = client.get(f"/api/v1/bundles/{b1['decision_id']}/export")
    assert r_export.status_code == 200
    assert "attachment;" in r_export.headers["content-disposition"]
    assert r_export.json()["bundle_hash"] == b1["bundle_hash"]

    # Run Act 2
    r_act2 = client.post("/api/v1/demos/act2")
    assert r_act2.status_code == 200
    b2 = r_act2.json()
    assert b2["verdict"] == "ESCALATE_TO_HUMAN"
    assert b2["prev_hash"] == b1["bundle_hash"]

    # Upload PDF document
    pdf_bytes = _make_minimal_pdf("Net Monthly Payroll Deposit: $6,400.00")
    r_upload = client.post(
        "/api/v1/decisions/upload",
        data={
            "domain_id": "loan_underwriting_v1.2",
            "source_ids": '["bank_statement"]',
        },
        files=[("files", ("statement.pdf", pdf_bytes, "application/pdf"))],
    )
    assert r_upload.status_code == 200
    b_pdf = r_upload.json()
    assert "bank_statement" in b_pdf["input_hashes"]

    # Verify chain integrity
    r_verify = client.get("/api/v1/bundles/verify")
    assert r_verify.status_code == 200
    assert r_verify.json()["valid"] is True
    assert r_verify.json()["checked_count"] == 3

    # Outcome submission & source weights check
    r_act3 = client.post("/api/v1/demos/act3")
    b3 = r_act3.json()
    r_out = client.post(
        "/api/v1/outcomes",
        json={
            "decision_id": b3["decision_id"],
            "actual_outcome": "LOAN_DEFAULTED",
            "post_mortem_facts": [{"field_name": "monthly_income", "verified_value": 3800}],
        },
    )
    assert r_out.status_code == 200
    assert r_out.json()["root_cause"] == "DATA_SOURCE_ERROR"
    assert r_out.json()["weight_delta"]["new_weight"] == 0.73

    r_sources = client.get("/api/v1/sources", params={"domain_id": "loan_underwriting_v1.2"})
    assert r_sources.status_code == 200
    tp = next(s for s in r_sources.json() if s["source_id"] == "third_party_income_api")
    assert tp["trust_weight"] == 0.73

    # Reset demo state
    r_reset = client.post("/api/v1/demo/reset")
    assert r_reset.status_code == 200
    r_bundles_after = client.get("/api/v1/bundles")
    assert r_bundles_after.json() == []
