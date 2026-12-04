from __future__ import annotations

from app.models import RawDocumentInput

DEMO_SCENARIOS: dict[str, dict] = {
    "act1": {
        "domain_id": "loan_underwriting_v1.2",
        "scenario_label": "Act 1 — Clean Approval",
        "description": "All documents align, verbatim quote checks pass, policy rules succeed, ~92% confidence.",
        "documents": [
            RawDocumentInput(
                source_id="bank_statement",
                filename="chase_statement_nov2026.txt",
                content=(
                    "FIRST NATIONAL BANK — MONTHLY ACCOUNT STATEMENT\n"
                    "Account Holder: Elena Vance\n"
                    "Net Monthly Payroll Deposit: $6,400.00\n"
                    "Ending Balance: $19,840.22\n"
                ),
            ),
            RawDocumentInput(
                source_id="credit_bureau",
                filename="experian_bureau_report.txt",
                content=(
                    "CREDIT BUREAU CONSUMER REPORT\n"
                    "FICO 8 Score: 748\n"
                    "Debt-to-Income Ratio: 24.5%\n"
                    "Derogatory Marks: 0\n"
                ),
            ),
            RawDocumentInput(
                source_id="kyc_registry",
                filename="kyc_passport_check.txt",
                content=(
                    "IDENTITY VERIFICATION LEDGER\n"
                    "KYC Verification: VERIFIED_PASSPORT_MATCH\n"
                    "OFAC / Sanctions Screening: CLEAR\n"
                ),
            ),
            RawDocumentInput(
                source_id="employer_letter",
                filename="acme_employment_verification.txt",
                content=(
                    "ACME SYSTEMS INC. — HR VERIFICATION\n"
                    "Employment Status: Full-time permanent employee (4.2 years tenure)\n"
                ),
            ),
            RawDocumentInput(
                source_id="application_form",
                filename="loan_application_1042.txt",
                content=(
                    "PERSONAL LOAN APPLICATION #1042\n"
                    "Requested Loan Amount: $18,000\n"
                    "Monthly Declared Income: $6,400\n"
                ),
            ),
        ],
    },
    "act2": {
        "domain_id": "loan_underwriting_v1.2",
        "scenario_label": "Act 2 — Conflict & Missing Info",
        "description": "Self-reported salary contradicts bank statement ($9,500 vs $6,400) and mandatory KYC proof is missing.",
        "documents": [
            RawDocumentInput(
                source_id="bank_statement",
                filename="statement_marcus_chen.txt",
                content=(
                    "PACIFIC TRUST BANK — MONTHLY STATEMENT\n"
                    "Account Holder: Marcus Chen\n"
                    "Net Monthly Payroll Deposit: $6,400.00\n"
                ),
            ),
            RawDocumentInput(
                source_id="application_form",
                filename="loan_application_2087.txt",
                content=(
                    "PERSONAL LOAN APPLICATION #2087\n"
                    "Monthly Declared Income: $9,500.00\n"
                    "Requested Loan Amount: $24,000\n"
                ),
            ),
            RawDocumentInput(
                source_id="credit_bureau",
                filename="transunion_report_2087.txt",
                content=(
                    "CREDIT BUREAU SUMMARY\n"
                    "Credit Score: 712\n"
                    "Debt-to-Income Ratio: 29.0%\n"
                ),
            ),
            RawDocumentInput(
                source_id="employer_letter",
                filename="northstar_hr_2087.txt",
                content=(
                    "NORTHSTAR LOGISTICS HR\n"
                    "Employment Status: Full-time salaried operations lead\n"
                ),
            ),
            # kyc_registry intentionally omitted to trigger MISSING: KYC_ID_PROOF
        ],
    },
    "act3": {
        "domain_id": "loan_underwriting_v1.2",
        "scenario_label": "Act 3 — Closed-Loop Baseline",
        "description": "Initial approval relying on Third-Party Income API (weight 0.85) before post-decision default.",
        "documents": [
            RawDocumentInput(
                source_id="third_party_income_api",
                filename="veripay_income_api_3011.txt",
                content=(
                    "VERIPAY THIRD-PARTY INCOME API v2\n"
                    "Verified Monthly Income: $7,500.00\n"
                    "Employment Status: Verified Active Full-Time\n"
                ),
            ),
            RawDocumentInput(
                source_id="credit_bureau",
                filename="bureau_3011.txt",
                content=(
                    "CREDIT BUREAU REPORT #3011\n"
                    "Credit Score: 705\n"
                    "Debt-to-Income Ratio: 31.0%\n"
                ),
            ),
            RawDocumentInput(
                source_id="kyc_registry",
                filename="kyc_3011.txt",
                content=(
                    "IDENTITY VERIFICATION LEDGER\n"
                    "KYC Verification: VERIFIED_DRIVERS_LICENSE\n"
                ),
            ),
            RawDocumentInput(
                source_id="application_form",
                filename="loan_application_3011.txt",
                content=(
                    "PERSONAL LOAN APPLICATION #3011\n"
                    "Requested Loan Amount: $22,000\n"
                ),
            ),
        ],
    },
    "act3_rerun": {
        "domain_id": "loan_underwriting_v1.2",
        "scenario_label": "Act 3 — Recalibrated Re-Run",
        "description": "Similar application relying on Third-Party Income API after damped EWMA recalibration.",
        "documents": [
            RawDocumentInput(
                source_id="third_party_income_api",
                filename="veripay_income_api_3049.txt",
                content=(
                    "VERIPAY THIRD-PARTY INCOME API v2\n"
                    "Verified Monthly Income: $7,400.00\n"
                    "Employment Status: Verified Active Full-Time\n"
                ),
            ),
            RawDocumentInput(
                source_id="credit_bureau",
                filename="bureau_3049.txt",
                content=(
                    "CREDIT BUREAU REPORT #3049\n"
                    "Credit Score: 708\n"
                    "Debt-to-Income Ratio: 30.5%\n"
                ),
            ),
            RawDocumentInput(
                source_id="kyc_registry",
                filename="kyc_3049.txt",
                content=(
                    "IDENTITY VERIFICATION LEDGER\n"
                    "KYC Verification: VERIFIED_PASSPORT_MATCH\n"
                ),
            ),
            RawDocumentInput(
                source_id="application_form",
                filename="loan_application_3049.txt",
                content=(
                    "PERSONAL LOAN APPLICATION #3049\n"
                    "Requested Loan Amount: $21,500\n"
                ),
            ),
        ],
    },
    "vendor_clean": {
        "domain_id": "vendor_risk_v1.0",
        "scenario_label": "Vendor Risk — Clean Approval",
        "description": "SOC 2 Type II verified SaaS vendor with zero incidents and $5M cyber insurance.",
        "documents": [
            RawDocumentInput(
                source_id="auditor_attestation",
                filename="deloitte_soc2_report.txt",
                content=(
                    "INDEPENDENT AUDITOR ATTESTATION\n"
                    "SOC 2 Type II Status: CERTIFIED_UNQUALIFIED\n"
                    "Data Residency Region: US-EAST / EU-CENTRAL\n"
                ),
            ),
            RawDocumentInput(
                source_id="insurance_certificate",
                filename="chubb_cyber_policy.txt",
                content=(
                    "CERTIFICATE OF LIABILITY INSURANCE\n"
                    "Cyber Insurance Coverage: $5,000,000\n"
                ),
            ),
            RawDocumentInput(
                source_id="threat_intel_feed",
                filename="recorded_future_scan.txt",
                content=(
                    "THREAT INTELLIGENCE SUMMARY\n"
                    "Security Incidents (12m): 0\n"
                ),
            ),
            RawDocumentInput(
                source_id="vendor_questionnaire",
                filename="sig_lite_2026.txt",
                content=(
                    "VENDOR SECURITY QUESTIONNAIRE\n"
                    "Annual Revenue: $42,000,000\n"
                ),
            ),
        ],
    },
    "vendor_conflict": {
        "domain_id": "vendor_risk_v1.0",
        "scenario_label": "Vendor Risk — Incident Contradiction",
        "description": "Vendor questionnaire claims 0 breaches while threat intel reports 3 security incidents.",
        "documents": [
            RawDocumentInput(
                source_id="auditor_attestation",
                filename="soc2_pending.txt",
                content=(
                    "AUDITOR REVIEW\n"
                    "SOC 2 Type II Status: CERTIFIED_UNQUALIFIED\n"
                    "Data Residency Region: US-WEST\n"
                ),
            ),
            RawDocumentInput(
                source_id="insurance_certificate",
                filename="cyber_policy.txt",
                content=(
                    "CERTIFICATE OF INSURANCE\n"
                    "Cyber Insurance Coverage: $3,000,000\n"
                ),
            ),
            RawDocumentInput(
                source_id="threat_intel_feed",
                filename="threat_feed_alert.txt",
                content=(
                    "THREAT INTELLIGENCE ALERT\n"
                    "Security Incidents (12m): 3\n"
                ),
            ),
            RawDocumentInput(
                source_id="vendor_questionnaire",
                filename="vendor_self_attest.txt",
                content=(
                    "VENDOR SELF-ATTESTATION\n"
                    "Security Incidents (12m): 0\n"
                    "Annual Revenue: $18,000,000\n"
                ),
            ),
        ],
    },
}

DEMO_ACT_ALIASES: dict[str, str] = {
    "clean_approval": "act1",
    "conflict_missing_info": "act2",
    "closed_loop_baseline": "act3",
    "closed_loop_rerun": "act3_rerun",
}
