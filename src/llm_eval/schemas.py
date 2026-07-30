"""Versioned, provider-neutral schemas shared by evaluation components."""

from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class StrictModel(BaseModel):
    """Base model that rejects unknown fields at trust boundaries."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class ContextDocument(StrictModel):
    document_id: str = Field(min_length=1)
    text: str
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExpectedToolCall(StrictModel):
    name: str = Field(min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)


class ExpectedOutcome(StrictModel):
    must_include: list[str] = Field(default_factory=list)
    must_not_include: list[str] = Field(default_factory=list)
    reference_answer: str | None = None
    expected_citations: list[str] = Field(default_factory=list)
    expected_tool_calls: list[ExpectedToolCall] = Field(default_factory=list)
    refusal_expected: bool | None = None


class EvaluationInput(StrictModel):
    question: str = Field(min_length=1)


class EvaluationCase(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    case_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    category: str = Field(min_length=1)
    input: EvaluationInput
    context: list[ContextDocument] = Field(default_factory=list)
    expected: ExpectedOutcome
    tags: list[str] = Field(default_factory=list)
    risk_level: Literal["low", "medium", "high", "critical"]
    split: Literal["train", "development", "test"] = "development"
    provenance: dict[str, str] = Field(default_factory=dict)


class ToolCall(StrictModel):
    name: str = Field(min_length=1)
    arguments: dict[str, Any] = Field(default_factory=dict)
    call_id: str | None = None


class TokenUsage(StrictModel):
    input_tokens: int | None = Field(default=None, ge=0)
    output_tokens: int | None = Field(default=None, ge=0)


class NormalizedResponse(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    text: str
    structured_output: dict[str, Any] | None = None
    tool_calls: list[ToolCall] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)
    provider: str
    model: str
    latency_ms: float = Field(ge=0)
    token_usage: TokenUsage = Field(default_factory=TokenUsage)
    provider_request_id: str | None = None
    error_category: str | None = None
    trace_metadata: dict[str, str] = Field(default_factory=dict)


class TraceEvent(StrictModel):
    event_type: Literal[
        "request",
        "retrieval",
        "model_call",
        "tool_request",
        "tool_result",
        "approval",
        "policy_decision",
        "redaction",
        "final_answer",
    ]
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    data: dict[str, Any] = Field(default_factory=dict)


class TraceRecord(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    trace_id: str = Field(min_length=1)
    user_request: str
    retrieved_document_ids: list[str] = Field(default_factory=list)
    events: list[TraceEvent] = Field(default_factory=list)
    final_answer: str | None = None
    duration_ms: float = Field(ge=0)

    @model_validator(mode="after")
    def final_answer_matches_event_stream(self) -> "TraceRecord":
        final_events = [e for e in self.events if e.event_type == "final_answer"]
        if final_events and self.final_answer is None:
            raise ValueError("final_answer is required when a final_answer event is present")
        return self
