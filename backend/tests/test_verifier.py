from app.config_loader import DomainRegistry
from app.engine.ingestion import ingest_raw_document
from app.engine.verifier import verify_extracted_claims, verify_quote_in_source
from app.models import ExtractedClaim, RawDocumentInput, VerificationStatus


def test_verify_quote_exact_and_whitespace_normalized():
    raw = "Statement 2026\nNet   Monthly   Payroll\nDeposit: $6,400.00"
    assert verify_quote_in_source("Deposit: $6,400.00", raw) is True
    assert verify_quote_in_source("Net Monthly Payroll Deposit: $6,400.00", raw) is True
    assert verify_quote_in_source("Net Monthly Payroll Deposit: $9,400.00", raw) is False


def test_verify_extracted_claims_flags_hallucination():
    domain = DomainRegistry().get("loan_underwriting_v1.2")
    doc = ingest_raw_document(
        RawDocumentInput(
            source_id="bank_statement",
            content="Net Monthly Payroll Deposit: $6,400.00",
        )
    )
    claims = [
        ExtractedClaim(
            field_name="monthly_income",
            raw_claim="Monthly Income: $6,400",
            normalized_value=6400,
            source_id="bank_statement",
            timestamp=doc.timestamp,
            verbatim_quote="Net Monthly Payroll Deposit: $6,400.00",
        ),
        ExtractedClaim(
            field_name="credit_score",
            raw_claim="Credit Score: 810",
            normalized_value=810,
            source_id="bank_statement",
            timestamp=doc.timestamp,
            verbatim_quote="FICO Score: 810 (hallucinated)",
        ),
    ]

    verified, warnings = verify_extracted_claims(
        claims=claims,
        documents=[doc],
        domain=domain,
        source_weights={"bank_statement": 0.95},
    )

    assert verified[0].verification_status == VerificationStatus.VERIFIED
    assert verified[0].effective_trust_weight == 0.95
    assert verified[0].warning is None

    assert verified[1].verification_status == VerificationStatus.UNVERIFIED_EXTRACTION
    assert verified[1].effective_trust_weight == 0.475  # 0.95 * 0.50
    assert verified[1].warning is not None
    assert len(warnings) == 1
    assert "UNVERIFIED_EXTRACTION" in warnings[0]
