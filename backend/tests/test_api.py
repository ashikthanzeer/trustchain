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

    # Evaluate a clean loan application via POST /api/v1/decisions and export JSON Proof Bundle
    r_clean = client.post(
        "/api/v1/decisions",
        json={
            "domain_id": "loan_underwriting_v1.2",
            "scenario_label": "Loan Application #1042",
            "documents": [
                {
                    "source_id": "bank_statement",
                    "content": "Net Monthly Payroll Deposit: $6,400.00",
                },
                {
                    "source_id": "credit_bureau",
                    "content": "FICO 8 Score: 748\nDebt-to-Income Ratio: 24.5%",
                },
                {
                    "source_id": "kyc_registry",
                    "content": "KYC Verification: VERIFIED_PASSPORT_MATCH",
                },
                {
                    "source_id": "employer_letter",
                    "content": "Employment Status: Full-time permanent employee",
                },
                {
                    "source_id": "application_form",
                    "content": "Requested Loan Amount: $18,000\nMonthly Declared Income: $6,400",
                },
            ],
        },
    )
    assert r_clean.status_code == 200
    b1 = r_clean.json()
    assert b1["verdict"] == "APPROVE"

    r_export = client.get(f"/api/v1/bundles/{b1['decision_id']}/export")
    assert r_export.status_code == 200
    assert "attachment;" in r_export.headers["content-disposition"]
    assert r_export.json()["bundle_hash"] == b1["bundle_hash"]

    # Evaluate a conflicting + missing KYC case via POST /api/v1/decisions
    r_conflict = client.post(
        "/api/v1/decisions",
        json={
            "domain_id": "loan_underwriting_v1.2",
            "scenario_label": "Loan Application #2087",
            "documents": [
                {
                    "source_id": "bank_statement",
                    "content": "Net Monthly Payroll Deposit: $6,400.00",
                },
                {
                    "source_id": "application_form",
                    "content": "Monthly Declared Income: $9,500.00\nRequested Loan Amount: $24,000",
                },
                {
                    "source_id": "credit_bureau",
                    "content": "Credit Score: 712\nDebt-to-Income Ratio: 29.0%",
                },
                {
                    "source_id": "employer_letter",
                    "content": "Employment Status: Full-time salaried operations lead",
                },
            ],
        },
    )
    assert r_conflict.status_code == 200
    b2 = r_conflict.json()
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

    # Outcome submission & source weights recalibration check
    r_api_case = client.post(
        "/api/v1/decisions",
        json={
            "domain_id": "loan_underwriting_v1.2",
            "scenario_label": "Loan Application #3011",
            "documents": [
                {
                    "source_id": "third_party_income_api",
                    "content": "Verified Monthly Income: $7,500.00\nEmployment Status: Verified Active Full-Time",
                },
                {
                    "source_id": "credit_bureau",
                    "content": "Credit Score: 705\nDebt-to-Income Ratio: 31.0%",
                },
                {
                    "source_id": "kyc_registry",
                    "content": "KYC Verification: VERIFIED_DRIVERS_LICENSE",
                },
                {
                    "source_id": "application_form",
                    "content": "Requested Loan Amount: $22,000",
                },
            ],
        },
    )
    assert r_api_case.status_code == 200
    b3 = r_api_case.json()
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

    # Ensure demo endpoints are not exposed in production
    assert client.post("/api/v1/demos/act1").status_code == 404
    assert client.post("/api/v1/demo/reset").status_code == 404
