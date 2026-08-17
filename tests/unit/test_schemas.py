from pathlib import Path

import pytest

from judgescope.datasets import DatasetError, load_jsonl
from judgescope.schemas import EvaluationCase, ExecutionTrace, NormalizedResponse, TraceRecord
from judgescope.traces import normalize_legacy_trace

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


def test_execution_trace_rejects_unknown_parent() -> None:
    with pytest.raises(ValueError, match="unknown parents"):
        ExecutionTrace.model_validate(
            {
                "trace_id": "trace-1",
                "agent_name": "agent",
                "agent_version": "1",
                "model_name": "model",
                "model_version": "1",
                "events": [
                    {
                        "event_id": "event-1",
                        "parent_event_ids": ["missing"],
                        "component": "tool",
                        "operation": "lookup",
                    }
                ],
            }
        )


def test_execution_trace_rejects_causal_cycle() -> None:
    with pytest.raises(ValueError, match="causal cycle"):
        ExecutionTrace.model_validate(
            {
                "trace_id": "trace-cycle",
                "agent_name": "agent",
                "agent_version": "1",
                "model_name": "model",
                "model_version": "1",
                "events": [
                    {
                        "event_id": "a",
                        "parent_event_ids": ["b"],
                        "component": "tool",
                        "operation": "a",
                    },
                    {
                        "event_id": "b",
                        "parent_event_ids": ["a"],
                        "component": "tool",
                        "operation": "b",
                    },
                ],
            }
        )


def test_legacy_trace_normalizes_to_explicit_causal_events() -> None:
    record = TraceRecord.model_validate(
        {
            "trace_id": "legacy-1",
            "user_request": "Can I get a refund?",
            "duration_ms": 12,
            "events": [
                {"event_type": "request", "data": {}},
                {"event_type": "model_call", "data": {"name": "draft"}},
                {"event_type": "final_answer", "data": {}},
            ],
            "final_answer": "I can help with that.",
        }
    )
    normalized = normalize_legacy_trace(record)
    assert normalized.metadata["normalized_from"] == "TraceRecord/1.0"
    assert normalized.events[-1].parent_event_ids == [normalized.events[-2].event_id]
