"""Load strict JudgeScope policies from YAML."""

from pathlib import Path
from typing import Any

import yaml  # type: ignore[import-untyped]
from pydantic import ValidationError

from .schemas import QualificationPolicy


class PolicyError(ValueError):
    """An actionable policy parsing or validation failure."""


def load_policy(path: Path) -> QualificationPolicy:
    try:
        raw: Any = yaml.safe_load(path.read_text(encoding="utf-8"))
        return QualificationPolicy.model_validate(raw)
    except (OSError, yaml.YAMLError, ValidationError, ValueError) as exc:
        raise PolicyError(f"invalid policy {path}: {exc}") from exc
