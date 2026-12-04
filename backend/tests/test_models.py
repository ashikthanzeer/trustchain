import pytest
from pydantic import ValidationError

from app.models import (
    CalibrationConfig,
    ConfidenceWeights,
    ConflictRule,
    DomainConfig,
    FieldSchema,
    PolicyAction,
    PolicyOperator,
    PolicyRule,
    SourceDefinition,
)


def _sample_domain_dict() -> dict:
    return {
        "domain_id": "test_domain_v1",
        "name": "Test Domain",
        "version": "1.0",
        "positive_outcomes": ["PAID"],
        "negative_outcomes": ["DEFAULTED"],
        "fields": [
            {"name": "monthly_income", "label": "Monthly Income", "field_type": "number", "required": True},
            {"name": "credit_score", "label": "Credit Score", "field_type": "number", "required": True},
        ],
        "conflict_rules": [
            {"field_name": "monthly_income", "rule_type": "relative_tolerance", "tolerance": 0.10}
        ],
        "policy_rules": [
            {
                "rule_id": "MIN_CREDIT",
                "description": "Credit score must be >= 620",
                "field_name": "credit_score",
                "operator": PolicyOperator.MIN,
                "threshold": 620,
                "action_on_fail": PolicyAction.REJECT,
            }
        ],
        "sources": [
            {"source_id": "bank_statement", "display_name": "Bank Statement", "base_trust_weight": 0.95}
        ],
        "confidence": {
            "w_coverage": 0.40,
            "w_reliability": 0.45,
            "w_conflict": 0.35,
            "w_calibration": 0.15,
            "tau_risk": 0.75,
        },
        "calibration": {"alpha": 0.25, "delta_max": 0.12, "s_min": 0.10, "s_max": 0.99},
    }


def test_valid_domain_config():
    cfg = DomainConfig.model_validate(_sample_domain_dict())
    assert cfg.domain_id == "test_domain_v1"
    assert "monthly_income" in cfg.field_map()
    assert "bank_statement" in cfg.source_map()


def test_domain_config_rejects_unknown_conflict_field():
    data = _sample_domain_dict()
    data["conflict_rules"] = [{"field_name": "nonexistent", "rule_type": "relative_tolerance", "tolerance": 0.1}]
    with pytest.raises(ValidationError, match="unknown field"):
        DomainConfig.model_validate(data)


def test_domain_config_rejects_unknown_policy_field():
    data = _sample_domain_dict()
    data["policy_rules"][0]["field_name"] = "ghost_field"
    with pytest.raises(ValidationError, match="unknown field"):
        DomainConfig.model_validate(data)


def test_calibration_bounds_validation():
    with pytest.raises(ValidationError, match="s_min"):
        CalibrationConfig(s_min=0.9, s_max=0.5)


def test_confidence_tau_risk_bounds():
    with pytest.raises(ValidationError):
        ConfidenceWeights(w_coverage=0.4, w_reliability=0.4, w_conflict=0.3, w_calibration=0.1, tau_risk=1.5)
