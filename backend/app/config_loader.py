from __future__ import annotations

import json
from pathlib import Path
from typing import Dict

import yaml
from pydantic import ValidationError

from app.models import DomainConfig

DEFAULT_CONFIG_DIR = Path(__file__).resolve().parent.parent / "configs"


class DomainConfigError(ValueError):
    """Raised when a domain configuration file cannot be loaded or validated."""


def load_domain_config_file(path: Path) -> DomainConfig:
    if not path.exists():
        raise DomainConfigError(f"Domain config file not found: {path}")

    raw_text = path.read_text(encoding="utf-8")
    try:
        if path.suffix.lower() == ".json":
            data = json.loads(raw_text)
        else:
            data = yaml.safe_load(raw_text)
    except Exception as exc:
        raise DomainConfigError(f"Failed to parse domain config '{path.name}': {exc}") from exc

    if not isinstance(data, dict):
        raise DomainConfigError(f"Domain config '{path.name}' must parse to a mapping/object")

    try:
        return DomainConfig.model_validate(data)
    except ValidationError as exc:
        raise DomainConfigError(f"Invalid domain config '{path.name}': {exc}") from exc


class DomainRegistry:
    def __init__(self, config_dir: Path | None = None) -> None:
        self.config_dir = config_dir or DEFAULT_CONFIG_DIR
        self._domains: Dict[str, DomainConfig] = {}
        self.reload()

    def reload(self) -> None:
        loaded: Dict[str, DomainConfig] = {}
        if not self.config_dir.exists():
            raise DomainConfigError(f"Config directory does not exist: {self.config_dir}")

        for path in sorted(self.config_dir.iterdir()):
            if path.suffix.lower() not in {".yaml", ".yml", ".json"}:
                continue
            cfg = load_domain_config_file(path)
            loaded[cfg.domain_id] = cfg

        if not loaded:
            raise DomainConfigError(f"No valid domain configs found in {self.config_dir}")
        self._domains = loaded

    def list_domains(self) -> list[DomainConfig]:
        return list(self._domains.values())

    def get(self, domain_id: str) -> DomainConfig:
        if domain_id not in self._domains:
            available = ", ".join(sorted(self._domains.keys()))
            raise DomainConfigError(f"Unknown domain_id '{domain_id}'. Available: {available}")
        return self._domains[domain_id]
