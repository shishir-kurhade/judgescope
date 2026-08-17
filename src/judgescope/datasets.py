"""Dataset loading and duplicate detection."""

import json
from collections.abc import Iterable
from pathlib import Path

from pydantic import ValidationError

from .schemas import EvaluationCase, ExecutionTrace, Judgment, QualificationCase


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


def _load_typed_jsonl[T](path: Path, model: type[T], identity_field: str) -> list[T]:
    records: list[T] = []
    seen: set[str] = set()
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw_line.strip():
            continue
        try:
            record = model.model_validate_json(raw_line)  # type: ignore[attr-defined]
        except (ValidationError, ValueError) as exc:
            raise DatasetError(f"{path}:{line_number}: invalid record: {exc}") from exc
        identity = str(getattr(record, identity_field))
        if identity in seen:
            raise DatasetError(f"{path}:{line_number}: duplicate {identity_field} {identity!r}")
        seen.add(identity)
        records.append(record)
    if not records:
        raise DatasetError(f"{path}: file contains no records")
    return records


def load_qualification_cases(path: Path) -> list[QualificationCase]:
    return _load_typed_jsonl(path, QualificationCase, "case_id")


def load_judgments(path: Path) -> list[Judgment]:
    """Load judgments; purpose is part of identity so one evaluator can serve multiple purposes."""
    records: list[Judgment] = []
    seen: set[tuple[str, str, str, str]] = set()
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not raw_line.strip():
            continue
        try:
            record = Judgment.model_validate_json(raw_line)
        except (ValidationError, ValueError) as exc:
            raise DatasetError(f"{path}:{line_number}: invalid judgment: {exc}") from exc
        identity = (
            record.case_id,
            record.evaluator_name,
            record.evaluator_version,
            record.purpose,
        )
        if identity in seen:
            raise DatasetError(f"{path}:{line_number}: duplicate judgment {identity!r}")
        seen.add(identity)
        records.append(record)
    if not records:
        raise DatasetError(f"{path}: file contains no judgments")
    return records


def load_execution_traces(path: Path) -> list[ExecutionTrace]:
    return _load_typed_jsonl(path, ExecutionTrace, "trace_id")
