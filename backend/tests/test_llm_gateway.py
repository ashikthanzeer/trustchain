import json

from app.config_loader import DomainRegistry
from app.engine.ingestion import ingest_raw_document
from app.llm.gateway import LLMGateway, LLMProviderError
from app.models import RawDocumentInput


def test_offline_deterministic_extraction():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    doc = ingest_raw_document(
        RawDocumentInput(
            source_id="bank_statement",
            content="Account Summary\nNet Monthly Payroll Deposit: $6,400.00\nRequested Loan Amount: $18,000",
        )
    )
    gateway = LLMGateway(groq_api_key="", gemini_api_key="", offline_mode=True)
    claims, meta = gateway.extract_claims(doc, domain)

    assert meta.provider == "offline"
    assert meta.badge_label == "OFFLINE · DETERMINISTIC"
    by_field = {c.field_name: c for c in claims}
    assert by_field["monthly_income"].normalized_value == 6400
    assert "$6,400.00" in by_field["monthly_income"].verbatim_quote
    assert by_field["loan_amount"].normalized_value == 18000
    assert "credit_score" not in by_field  # must not fabricate missing fields


def test_groq_rate_limit_triggers_gemini_fallback():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    doc = ingest_raw_document(
        RawDocumentInput(
            source_id="bank_statement",
            content="Net Monthly Payroll Deposit: $6,400.00",
        )
    )

    def failing_groq(model: str, sys_p: str, usr_p: str) -> str:
        raise LLMProviderError("HTTP 429 rate limit exceeded on Groq")

    def working_gemini(sys_p: str, usr_p: str) -> str:
        return json.dumps(
            {
                "claims": [
                    {
                        "field_name": "monthly_income",
                        "raw_claim": "Monthly Income: $6,400.00",
                        "normalized_value": 6400,
                        "verbatim_quote": "Net Monthly Payroll Deposit: $6,400.00",
                    }
                ]
            }
        )

    gateway = LLMGateway(
        offline_mode=False,
        groq_caller=failing_groq,
        gemini_caller=working_gemini,
    )
    claims, meta = gateway.extract_claims(doc, domain)

    assert len(claims) == 1
    assert claims[0].normalized_value == 6400
    assert meta.provider == "gemini"
    assert meta.fallback_triggered is True
    assert "429" in (meta.fallback_reason or "")
    assert meta.badge_label == "GEMINI · FALLBACK"
