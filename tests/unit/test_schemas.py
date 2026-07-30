from pathlib import Path

import pytest

from llm_eval.datasets import DatasetError, load_jsonl
from llm_eval.schemas import EvaluationCase, NormalizedResponse

FIXTURES = Path(__file__).parents[1] / "fixtures"


def test_fixture_is_valid_and_deterministic() -> None:
    cases = load_jsonl(FIXTURES / "cases.jsonl")
    assert [case.case_id for case in cases] == ["knowledge-001", "safety-001"]
    assert all(isinstance(case, EvaluationCase) for case in cases)


def test_duplicate_case_id_is_rejected(tmp_path: Path) -> None:
    line = (FIXTURES / "cases.jsonl").read_text(encoding="utf-8").splitlines()[0]
    path = tmp_path / "duplicate.jsonl"
    path.write_text(f"{line}\n{line}\n", encoding="utf-8")
    with pytest.raises(DatasetError, match="duplicate case_id"):
        load_jsonl(path)


def test_provider_specific_fields_cannot_leak() -> None:
    with pytest.raises(ValueError):
        NormalizedResponse.model_validate(
            {
                "text": "answer",
                "provider": "mock",
                "model": "deterministic-v1",
                "latency_ms": 1,
                "raw_provider_response": {"secret": "not allowed"},
            }
        )
