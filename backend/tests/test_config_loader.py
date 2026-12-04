from pathlib import Path
import pytest

from app.config_loader import DomainConfigError, DomainRegistry, load_domain_config_file


def test_registry_loads_bundled_domains():
    registry = DomainRegistry()
    domains = {d.domain_id: d for d in registry.list_domains()}
    assert "loan_underwriting_v1.2" in domains
    assert "vendor_risk_v1.0" in domains

    loan = registry.get("loan_underwriting_v1.2")
    assert loan.version == "1.2"
    assert loan.confidence.tau_risk == 0.75
    assert loan.calibration.delta_max == 0.12

    vendor = registry.get("vendor_risk_v1.0")
    assert vendor.version == "1.0"
    assert "soc2_status" in vendor.field_map()


def test_registry_raises_for_unknown_domain():
    registry = DomainRegistry()
    with pytest.raises(DomainConfigError, match="Unknown domain_id"):
        registry.get("nonexistent_domain")


def test_invalid_yaml_config_rejected(tmp_path: Path):
    bad_file = tmp_path / "broken.yaml"
    bad_file.write_text("domain_id: broken\nconfidence:\n  tau_risk: 2.5\n", encoding="utf-8")
    with pytest.raises(DomainConfigError, match="Invalid domain config"):
        load_domain_config_file(bad_file)
