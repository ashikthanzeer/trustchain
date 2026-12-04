import type {
  ActiveModelMetadata,
  ProofBundle,
  RootCauseCategory,
  Verdict,
} from "./types";

const SOURCE_LABELS: Record<string, string> = {
  bank_statement: "Bank Statement",
  credit_bureau: "Credit Bureau",
  kyc_registry: "KYC Registry",
  employer_letter: "Employer Letter",
  third_party_income_api: "Third-Party Income API",
  application_form: "Loan Application",
  auditor_attestation: "SOC 2 Auditor",
  insurance_certificate: "Insurance Certificate",
  threat_intel_feed: "Threat Intel Feed",
  vendor_questionnaire: "Vendor Questionnaire",
};

const FIELD_LABELS: Record<string, string> = {
  monthly_income: "Monthly Income",
  credit_score: "Credit Score",
  debt_to_income: "Debt-to-Income Ratio",
  employment_status: "Employment Status",
  kyc_id_proof: "KYC ID Proof",
  loan_amount: "Loan Amount",
  soc2_status: "SOC 2 Status",
  annual_revenue: "Annual Revenue",
  security_incidents_12m: "Security Incidents (12m)",
  cyber_insurance_usd: "Cyber Insurance",
  data_residency: "Data Residency",
};

export function formatVerdict(verdict: Verdict): string {
  switch (verdict) {
    case "APPROVE":
      return "Approved";
    case "REJECT":
      return "Rejected";
    case "ESCALATE_TO_HUMAN":
      return "Needs Human Review";
  }
}

export function formatVerdictShort(verdict: Verdict): string {
  switch (verdict) {
    case "APPROVE":
      return "Approved";
    case "REJECT":
      return "Rejected";
    case "ESCALATE_TO_HUMAN":
      return "Needs Review";
  }
}

export function verdictColor(verdict: Verdict): string {
  switch (verdict) {
    case "APPROVE":
      return "#34D399";
    case "REJECT":
      return "#F87171";
    case "ESCALATE_TO_HUMAN":
      return "#FBBF24";
  }
}

export function verdictBg(verdict: Verdict): string {
  switch (verdict) {
    case "APPROVE":
      return "rgba(52, 211, 153, 0.12)";
    case "REJECT":
      return "rgba(248, 113, 113, 0.12)";
    case "ESCALATE_TO_HUMAN":
      return "rgba(251, 191, 36, 0.12)";
  }
}

export function formatSourceName(sourceId?: string | null, fallbackDisplay?: string | null): string {
  if (sourceId && SOURCE_LABELS[sourceId]) {
    return SOURCE_LABELS[sourceId];
  }
  if (sourceId) {
    return sourceId
      .split("_")
      .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
      .join(" ");
  }
  return fallbackDisplay || "Document Source";
}

export function formatFieldName(fieldName?: string | null): string {
  if (!fieldName) return "Evidence";
  if (FIELD_LABELS[fieldName]) return FIELD_LABELS[fieldName];
  return fieldName
    .split("_")
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1))
    .join(" ");
}

export function formatModelPill(meta: ActiveModelMetadata | null): string {
  if (!meta || meta.provider === "offline") {
    return meta?.fallback_triggered ? "Offline Fallback" : "Offline Mode";
  }
  if (meta.provider === "groq") {
    return "Groq · Llama 3.3";
  }
  if (meta.provider === "gemini") {
    return meta.fallback_triggered ? "Gemini Fallback" : "Gemini 2.5 Flash";
  }
  return meta.badge_label;
}

export function formatRootCauseLabel(rootCause?: RootCauseCategory | null): string {
  switch (rootCause) {
    case "DATA_SOURCE_ERROR":
      return "Inaccurate Data Source";
    case "CONFLICT_MISHANDLING":
      return "Under-Penalized Conflict";
    case "POLICY_GAP":
      return "Policy Threshold Gap";
    case "REASONING_FAILURE":
      return "Reasoning Error";
    case "EXTERNAL_SHOCK":
      return "External Shock (Zero Source Blame)";
    default:
      return "Outcome Confirmed";
  }
}

export function formatPlainTakeaway(bundle: ProofBundle): string {
  const { audit_report, policy_evaluation, confidence, verdict } = bundle;
  const parts: string[] = [];

  if (audit_report.conflicts.length > 0) {
    const c = audit_report.conflicts[0];
    const fieldLabel = formatFieldName(c.field_or_topic);
    const srcA = formatSourceName(c.source_ids[0]);
    const srcB = formatSourceName(c.source_ids[1]);
    parts.push(`${fieldLabel} conflicts between ${srcA} and ${srcB}`);
    if (audit_report.conflicts.length > 1) {
      parts.push(`+${audit_report.conflicts.length - 1} more conflict`);
    }
  }

  if (audit_report.missing_fields.length > 0) {
    const missingNames = audit_report.missing_fields.map((f) => formatFieldName(f)).join(", ");
    parts.push(`${missingNames} ${audit_report.missing_fields.length === 1 ? "is" : "are"} missing`);
  }

  if (audit_report.extraction_warnings.length > 0) {
    parts.push(
      `${audit_report.extraction_warnings.length} unverified quote${
        audit_report.extraction_warnings.length === 1 ? "" : "s"
      } flagged`
    );
  }

  if (verdict === "REJECT") {
    const failed = policy_evaluation.results.find((r) => !r.passed);
    if (failed) {
      return `Blocked by policy rule: ${failed.description} (${failed.reason}).`;
    }
    return "Rejected due to mandatory compliance policy failure.";
  }

  if (verdict === "ESCALATE_TO_HUMAN") {
    if (parts.length > 0) {
      const joined = parts.join(", ");
      const pct = (confidence.composite_score * 100).toFixed(1);
      const minPct = (confidence.tau_risk * 100).toFixed(0);
      if (confidence.escalated_by_threshold) {
        return `${joined} — Trust Score (${pct}%) fell below the ${minPct}% approval minimum.`;
      }
      return `${joined} — routed for human review before finalizing.`;
    }
    return `Trust Score (${(confidence.composite_score * 100).toFixed(1)}%) is below the ${(
      confidence.tau_risk * 100
    ).toFixed(0)}% approval minimum.`;
  }

  // APPROVE
  return `All ${audit_report.verified_required_count} required documents verified with zero conflicts and a ${(
    confidence.composite_score * 100
  ).toFixed(1)}% Trust Score.`;
}
