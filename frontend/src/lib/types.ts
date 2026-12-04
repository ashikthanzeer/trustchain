export type Verdict = "APPROVE" | "REJECT" | "ESCALATE_TO_HUMAN";
export type EdgeType = "SUPPORTS" | "CONTRADICTS" | "DEPENDS_ON";
export type ConflictSeverity = "low" | "medium" | "high" | "critical";
export type RootCauseCategory =
  | "DATA_SOURCE_ERROR"
  | "CONFLICT_MISHANDLING"
  | "POLICY_GAP"
  | "REASONING_FAILURE"
  | "EXTERNAL_SHOCK";

export interface FieldSchema {
  name: string;
  label: string;
  field_type: "number" | "string" | "boolean";
  required: boolean;
  critical: boolean;
  topic?: string | null;
  unit?: string | null;
}

export interface SourceDefinition {
  source_id: string;
  display_name: string;
  base_trust_weight: number;
}

export interface PolicyRule {
  rule_id: string;
  description: string;
  field_name: string;
  operator: string;
  threshold?: unknown;
  action_on_fail: string;
}

export interface DomainConfig {
  domain_id: string;
  name: string;
  version: string;
  description: string;
  positive_outcomes: string[];
  negative_outcomes: string[];
  fields: FieldSchema[];
  policy_rules: PolicyRule[];
  sources: SourceDefinition[];
  confidence: {
    w_coverage: number;
    w_reliability: number;
    w_conflict: number;
    w_calibration: number;
    tau_risk: number;
  };
}

export interface GraphNodeData {
  id: string;
  node_type: "evidence" | "missing" | "criterion" | "decision";
  label: string;
  field_name?: string | null;
  normalized_value?: unknown;
  claim?: string | null;
  source_id?: string | null;
  source_display_name?: string | null;
  timestamp?: string | null;
  source_trust_weight?: number | null;
  effective_trust_weight?: number | null;
  verbatim_quote?: string | null;
  verification_status?: string | null;
  status_color: "verified" | "conflict" | "warning" | "missing" | "neutral";
  tier: number;
  position: { x: number; y: number };
}

export interface GraphEdgeData {
  id: string;
  source: string;
  target: string;
  edge_type: EdgeType;
  label?: string | null;
  severity?: ConflictSeverity | null;
  explanation?: string | null;
}

export interface ConflictFinding {
  conflict_id: string;
  tier: "TIER_1_DETERMINISTIC" | "TIER_2_SEMANTIC";
  field_or_topic: string;
  node_ids: string[];
  source_ids: string[];
  severity: ConflictSeverity;
  penalty_value: number;
  explanation: string;
  discrepancy_ratio?: number | null;
}

export interface AuditReport {
  conflicts: ConflictFinding[];
  missing_fields: string[];
  missing_critical_fields: string[];
  extraction_warnings: string[];
  evidence_coverage: number;
  verified_required_count: number;
  total_required_count: number;
}

export interface PolicyCheckResult {
  rule_id: string;
  description: string;
  passed: boolean;
  action_on_fail: string;
  observed_value?: unknown;
  reason: string;
}

export interface PolicyEvaluation {
  results: PolicyCheckResult[];
  hard_override_verdict?: Verdict | null;
  violated_rule_ids: string[];
}

export interface ConfidenceBreakdown {
  composite_score: number;
  tau_risk: number;
  e_cov: number;
  s_rel: number;
  p_conf: number;
  h_cal: number;
  w_coverage: number;
  w_reliability: number;
  w_conflict: number;
  w_calibration: number;
  contrib_coverage: number;
  contrib_reliability: number;
  contrib_conflict: number;
  contrib_calibration: number;
  escalated_by_threshold: boolean;
  escalation_reasons: string[];
}

export interface ActiveModelMetadata {
  provider: string;
  extraction_model: string;
  semantic_model: string;
  fallback_triggered: boolean;
  fallback_reason?: string | null;
  badge_label: string;
}

export interface ProofBundle {
  schema_version: string;
  decision_id: string;
  created_at: string;
  domain_id: string;
  domain_name: string;
  policy_version: string;
  scenario_label?: string | null;
  input_hashes: Record<string, string>;
  evidence_graph: {
    nodes: GraphNodeData[];
    edges: GraphEdgeData[];
    is_dag: boolean;
  };
  audit_report: AuditReport;
  policy_evaluation: PolicyEvaluation;
  confidence: ConfidenceBreakdown;
  verdict: Verdict;
  verdict_summary: string;
  model_metadata: ActiveModelMetadata;
  prev_hash: string;
  bundle_hash: string;
}

export interface ProofBundleSummary {
  decision_id: string;
  created_at: string;
  domain_id: string;
  domain_name: string;
  policy_version: string;
  scenario_label?: string | null;
  verdict: Verdict;
  confidence_score: number;
  conflict_count: number;
  missing_count: number;
  prev_hash: string;
  bundle_hash: string;
}

export interface ChainVerificationResult {
  valid: boolean;
  checked_count: number;
  head_hash?: string | null;
  failed_decision_id?: string | null;
  reason?: string | null;
}

export interface WeightDelta {
  source_id: string;
  source_display_name: string;
  old_weight: number;
  new_weight: number;
  delta: number;
  raw_ewma_drop?: number | null;
  capped: boolean;
}

export interface OutcomeAttributionResult {
  event_id: string;
  decision_id: string;
  domain_id: string;
  original_verdict: Verdict;
  actual_outcome: string;
  mismatch: boolean;
  root_cause?: RootCauseCategory | null;
  implicated_source_id?: string | null;
  implicated_node_id?: string | null;
  implicated_conflict_id?: string | null;
  implicated_policy_rule_id?: string | null;
  explanation: string;
  weight_delta?: WeightDelta | null;
  created_at: string;
}

export interface SourceTrustRecord {
  domain_id: string;
  source_id: string;
  display_name: string;
  trust_weight: number;
  base_weight: number;
  updated_at: string;
  delta_from_base: number;
}

export interface HealthResponse {
  status: string;
  model: ActiveModelMetadata;
  chain_valid: boolean;
  bundle_count: number;
}
