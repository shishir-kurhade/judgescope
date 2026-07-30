"""Dataset loading and duplicate detection."""

import json
from collections.abc import Iterable
from pathlib import Path

from pydantic import ValidationError

from .schemas import EvaluationCase


class DatasetError(ValueError):
    """An actionable validation failure in a dataset."""


def load_jsonl(path: Path) -> list[EvaluationCase]:
    """Load and validate a JSONL dataset without exposing hidden fields."""
    cases: list[EvaluationCase] = []
    seen: set[str] = set()
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw_line.strip():
            continue
        try:
            case = EvaluationCase.model_validate_json(raw_line)
        except (ValidationError, ValueError) as exc:
            raise DatasetError(f"{path}:{line_number}: invalid evaluation case: {exc}") from exc
        if case.case_id in seen:
            raise DatasetError(f"{path}:{line_number}: duplicate case_id {case.case_id!r}")
        seen.add(case.case_id)
        cases.append(case)
    if not cases:
        raise DatasetError(f"{path}: dataset contains no cases")
    return cases


def dump_jsonl(cases: Iterable[EvaluationCase]) -> str:
    """Serialize validated cases deterministically."""
    return (
        "\n".join(
            json.dumps(case.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
            for case in cases
        )
        + "\n"
    )
