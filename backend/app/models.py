from __future__ import annotations

from enum import Enum
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field, field_validator, model_validator


class VerificationStatus(str, Enum):
    VERIFIED = "VERIFIED"
    UNVERIFIED_EXTRACTION = "UNVERIFIED_EXTRACTION"


class EdgeType(str, Enum):
    SUPPORTS = "SUPPORTS"
    CONTRADICTS = "CONTRADICTS"
    DEPENDS_ON = "DEPENDS_ON"


class ConflictSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ConflictTier(str, Enum):
    TIER_1_DETERMINISTIC = "TIER_1_DETERMINISTIC"
    TIER_2_SEMANTIC = "TIER_2_SEMANTIC"


class Verdict(str, Enum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    ESCALATE_TO_HUMAN = "ESCALATE_TO_HUMAN"


class PolicyAction(str, Enum):
    REJECT = "REJECT"
    ESCALATE_TO_HUMAN = "ESCALATE_TO_HUMAN"


class PolicyOperator(str, Enum):
    MIN = "min"
    MAX = "max"
    EQUALS = "equals"
    IN = "in"
    NOT_IN = "not_in"
    RATIO_MAX = "ratio_max"
    MUST_BE_VERIFIED = "must_be_verified"


class RootCauseCategory(str, Enum):
    DATA_SOURCE_ERROR = "DATA_SOURCE_ERROR"
    CONFLICT_MISHANDLING = "CONFLICT_MISHANDLING"
    POLICY_GAP = "POLICY_GAP"
    REASONING_FAILURE = "REASONING_FAILURE"
    EXTERNAL_SHOCK = "EXTERNAL_SHOCK"


# ---------------------------------------------------------------------------
# Domain Configuration Schemas
# ---------------------------------------------------------------------------


class FieldSchema(BaseModel):
    name: str = Field(..., min_length=1)
    label: str = Field(..., min_length=1)
    field_type: Literal["number", "string", "boolean"]
    required: bool = True
    critical: bool = False
    topic: Optional[str] = None
    unit: Optional[str] = None
    extraction_patterns: list[str] = Field(default_factory=list)


class ConflictRule(BaseModel):
    field_name: str = Field(..., min_length=1)
    rule_type: Literal["relative_tolerance", "absolute_tolerance", "exact_match"] = "relative_tolerance"
    tolerance: float = Field(default=0.10, ge=0.0)
    severity: ConflictSeverity = ConflictSeverity.HIGH


class PolicyRule(BaseModel):
    rule_id: str = Field(..., min_length=1)
    description: str = Field(..., min_length=1)
    field_name: str = Field(..., min_length=1)
    operator: PolicyOperator
    threshold: Any = None
    secondary_field: Optional[str] = None
    action_on_fail: PolicyAction = PolicyAction.REJECT


class ConfidenceWeights(BaseModel):
    w_coverage: float = Field(..., ge=0.0, le=1.0)
    w_reliability: float = Field(..., ge=0.0, le=1.0)
    w_conflict: float = Field(..., ge=0.0, le=2.0)
    w_calibration: float = Field(..., ge=0.0, le=1.0)
    tau_risk: float = Field(..., gt=0.0, lt=1.0)
    baseline_h_cal: float = Field(default=0.35, ge=-1.0, le=1.0)
    unverified_weight_multiplier: float = Field(default=0.5, ge=0.0, le=1.0)


class CalibrationConfig(BaseModel):
    alpha: float = Field(default=0.25, gt=0.0, le=1.0)
    delta_max: float = Field(default=0.12, gt=0.0, le=1.0)
    s_min: float = Field(default=0.10, ge=0.0, lt=1.0)
    s_max: float = Field(default=0.99, gt=0.0, le=1.0)
    y_obs_failure: float = Field(default=0.0, ge=0.0, le=1.0)
    y_obs_success: float = Field(default=1.0, ge=0.0, le=1.0)
    positive_nudge_cap: float = Field(default=0.02, ge=0.0, le=0.2)

    @model_validator(mode="after")
    def validate_bounds(self) -> "CalibrationConfig":
        if self.s_min >= self.s_max:
            raise ValueError("s_min must be strictly less than s_max")
        return self


class SourceDefinition(BaseModel):
    source_id: str = Field(..., min_length=1)
    display_name: str = Field(..., min_length=1)
    base_trust_weight: float = Field(..., ge=0.0, le=1.0)


class DomainConfig(BaseModel):
    domain_id: str = Field(..., min_length=1)
    name: str = Field(..., min_length=1)
    version: str = Field(..., min_length=1)
    description: str = ""
    positive_outcomes: list[str] = Field(..., min_length=1)
    negative_outcomes: list[str] = Field(..., min_length=1)
    fields: list[FieldSchema] = Field(..., min_length=1)
    conflict_rules: list[ConflictRule] = Field(default_factory=list)
    semantic_topics: list[str] = Field(default_factory=list)
    policy_rules: list[PolicyRule] = Field(..., min_length=1)
    sources: list[SourceDefinition] = Field(..., min_length=1)
    confidence: ConfidenceWeights
    calibration: CalibrationConfig = Field(default_factory=CalibrationConfig)

    @model_validator(mode="after")
    def validate_references(self) -> "DomainConfig":
        field_names = {f.name for f in self.fields}
        for cr in self.conflict_rules:
            if cr.field_name not in field_names:
                raise ValueError(f"Conflict rule references unknown field '{cr.field_name}'")
        for pr in self.policy_rules:
            if pr.field_name not in field_names:
                raise ValueError(f"Policy rule '{pr.rule_id}' references unknown field '{pr.field_name}'")
            if pr.secondary_field and pr.secondary_field not in field_names:
                raise ValueError(
                    f"Policy rule '{pr.rule_id}' references unknown secondary field '{pr.secondary_field}'"
                )
        return self

    def field_map(self) -> dict[str, FieldSchema]:
        return {f.name: f for f in self.fields}

    def source_map(self) -> dict[str, SourceDefinition]:
        return {s.source_id: s for s in self.sources}


# ---------------------------------------------------------------------------
# Layer 1-5 Runtime & Proof Bundle Schemas
# ---------------------------------------------------------------------------


class RawDocumentInput(BaseModel):
    source_id: str = Field(..., min_length=1)
    filename: Optional[str] = None
    content: str
    content_type: str = "text/plain"
    timestamp: Optional[str] = None


class DecisionRequest(BaseModel):
    domain_id: str = "loan_underwriting_v1.2"
    scenario_label: Optional[str] = None
    documents: list[RawDocumentInput] = Field(..., min_length=1)


class IngestedDocument(BaseModel):
    source_id: str
    filename: str
    raw_text: str
    content_sha256: str
    timestamp: str
    char_count: int


class ExtractedClaim(BaseModel):
    field_name: str
    raw_claim: str
    normalized_value: Any
    source_id: str
    timestamp: str
    verbatim_quote: str


class VerifiedClaim(ExtractedClaim):
    node_id: str
    verification_status: VerificationStatus
    base_source_trust_weight: float
    effective_trust_weight: float
    warning: Optional[str] = None
    topic: Optional[str] = None


class GraphNode(BaseModel):
    id: str
    node_type: Literal["evidence", "missing", "criterion", "decision"]
    label: str
    field_name: Optional[str] = None
    normalized_value: Any = None
    claim: Optional[str] = None
    source_id: Optional[str] = None
    source_display_name: Optional[str] = None
    timestamp: Optional[str] = None
    source_trust_weight: Optional[float] = None
    effective_trust_weight: Optional[float] = None
    verbatim_quote: Optional[str] = None
    verification_status: Optional[str] = None
    status_color: Literal["verified", "conflict", "warning", "missing", "neutral"] = "neutral"
    tier: int = 0
    position: dict[str, float] = Field(default_factory=lambda: {"x": 0.0, "y": 0.0})


class GraphEdge(BaseModel):
    id: str
    source: str
    target: str
    edge_type: EdgeType
    label: Optional[str] = None
    severity: Optional[ConflictSeverity] = None
    explanation: Optional[str] = None


class SerializedEvidenceGraph(BaseModel):
    nodes: list[GraphNode]
    edges: list[GraphEdge]
    is_dag: bool = True


class ConflictFinding(BaseModel):
    conflict_id: str
    tier: ConflictTier
    field_or_topic: str
    node_ids: list[str]
    source_ids: list[str]
    severity: ConflictSeverity
    penalty_value: float
    explanation: str
    discrepancy_ratio: Optional[float] = None


class AuditReport(BaseModel):
    conflicts: list[ConflictFinding] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    missing_critical_fields: list[str] = Field(default_factory=list)
    extraction_warnings: list[str] = Field(default_factory=list)
    evidence_coverage: float = Field(..., ge=0.0, le=1.0)
    verified_required_count: int = 0
    total_required_count: int = 0


class PolicyCheckResult(BaseModel):
    rule_id: str
    description: str
    passed: bool
    action_on_fail: PolicyAction
    observed_value: Any = None
    reason: str


class PolicyEvaluation(BaseModel):
    results: list[PolicyCheckResult] = Field(default_factory=list)
    hard_override_verdict: Optional[Verdict] = None
    violated_rule_ids: list[str] = Field(default_factory=list)


class ConfidenceBreakdown(BaseModel):
    composite_score: float = Field(..., ge=0.0, le=1.0)
    tau_risk: float = Field(..., gt=0.0, lt=1.0)
    e_cov: float
    s_rel: float
    p_conf: float
    h_cal: float
    w_coverage: float
    w_reliability: float
    w_conflict: float
    w_calibration: float
    contrib_coverage: float
    contrib_reliability: float
    contrib_conflict: float
    contrib_calibration: float
    escalated_by_threshold: bool
    escalation_reasons: list[str] = Field(default_factory=list)


class ActiveModelMetadata(BaseModel):
    provider: str
    extraction_model: str
    semantic_model: str
    fallback_triggered: bool = False
    fallback_reason: Optional[str] = None
    badge_label: str


class ProofBundlePayload(BaseModel):
    schema_version: str = "1.0"
    decision_id: str
    created_at: str
    domain_id: str
    domain_name: str
    policy_version: str
    scenario_label: Optional[str] = None
    input_hashes: dict[str, str]
    evidence_graph: SerializedEvidenceGraph
    audit_report: AuditReport
    policy_evaluation: PolicyEvaluation
    confidence: ConfidenceBreakdown
    verdict: Verdict
    verdict_summary: str
    model_metadata: ActiveModelMetadata
    prev_hash: str


class ProofBundle(ProofBundlePayload):
    bundle_hash: str


class ProofBundleSummary(BaseModel):
    decision_id: str
    created_at: str
    domain_id: str
    domain_name: str
    policy_version: str
    scenario_label: Optional[str] = None
    verdict: Verdict
    confidence_score: float
    conflict_count: int
    missing_count: int
    prev_hash: str
    bundle_hash: str


class ChainVerificationResult(BaseModel):
    valid: bool
    checked_count: int
    head_hash: Optional[str] = None
    failed_decision_id: Optional[str] = None
    reason: Optional[str] = None


# ---------------------------------------------------------------------------
# Layer 6: Outcome Attribution & Calibration Schemas
# ---------------------------------------------------------------------------


class PostMortemFact(BaseModel):
    field_name: str = Field(..., min_length=1)
    verified_value: Any
    note: Optional[str] = None


class OutcomeSubmission(BaseModel):
    decision_id: str = Field(..., min_length=1)
    actual_outcome: str = Field(..., min_length=1)
    post_mortem_facts: list[PostMortemFact] = Field(default_factory=list)
    external_shock: bool = False
    external_shock_reason: Optional[str] = None
    notes: Optional[str] = None


class WeightDelta(BaseModel):
    source_id: str
    source_display_name: str
    old_weight: float
    new_weight: float
    delta: float
    raw_ewma_drop: Optional[float] = None
    capped: bool = False


class OutcomeAttributionResult(BaseModel):
    event_id: str
    decision_id: str
    domain_id: str
    original_verdict: Verdict
    actual_outcome: str
    mismatch: bool
    root_cause: Optional[RootCauseCategory] = None
    implicated_source_id: Optional[str] = None
    implicated_node_id: Optional[str] = None
    implicated_conflict_id: Optional[str] = None
    implicated_policy_rule_id: Optional[str] = None
    explanation: str
    weight_delta: Optional[WeightDelta] = None
    created_at: str


class SourceTrustRecord(BaseModel):
    domain_id: str
    source_id: str
    display_name: str
    trust_weight: float
    base_weight: float
    updated_at: str
    delta_from_base: float

    @field_validator("trust_weight", "base_weight")
    @classmethod
    def check_weight_range(cls, v: float) -> float:
        if not 0.0 <= v <= 1.0:
            raise ValueError("weight must be between 0.0 and 1.0")
        return v
