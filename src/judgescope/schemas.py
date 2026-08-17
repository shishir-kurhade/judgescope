"""Versioned, provider-neutral schemas shared by JudgeScope components."""

from datetime import UTC, datetime
from enum import StrEnum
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


class QualificationStatus(StrEnum):
    """A scoped decision about whether an evaluator can be relied upon."""

    QUALIFIED = "QUALIFIED"
    REVIEW = "REVIEW"
    NOT_QUALIFIED = "NOT_QUALIFIED"
    INSUFFICIENT_EVIDENCE = "INSUFFICIENT_EVIDENCE"


class QualificationCase(StrictModel):
    """A human-labelled example used to qualify an evaluator."""

    schema_version: Literal["1.0"] = "1.0"
    case_id: str = Field(pattern=r"^[a-z0-9][a-z0-9_-]*$")
    purpose: str = Field(min_length=1)
    input: dict[str, Any]
    response: str
    human_label: bool
    risk_level: Literal["low", "medium", "high", "critical"]
    slices: dict[str, str] = Field(default_factory=dict)
    perturbation_group: str | None = None
    trace_id: str | None = None


class Judgment(StrictModel):
    """A normalized judgment produced by any evaluator implementation."""

    schema_version: Literal["1.0"] = "1.0"
    case_id: str = Field(min_length=1)
    evaluator_name: str = Field(min_length=1)
    evaluator_version: str = Field(min_length=1)
    purpose: str = Field(min_length=1)
    label: bool
    score: float | None = Field(default=None, ge=0, le=1)
    explanation: str = ""
    metadata: dict[str, str] = Field(default_factory=dict)


class RequiredSlice(StrictModel):
    field: str = Field(min_length=1)
    value: str = Field(min_length=1)
    min_examples: int = Field(ge=1)


class ForbiddenEdge(StrictModel):
    source: str = Field(min_length=1)
    target: str = Field(min_length=1)


class QualificationPolicy(StrictModel):
    """Versioned evidence requirements for one evaluation purpose."""

    schema_version: Literal["1.0"] = "1.0"
    name: str = Field(min_length=1)
    purpose: str = Field(min_length=1)
    min_labeled_examples: int = Field(ge=1)
    min_agreement: float = Field(ge=0, le=1)
    max_false_pass_rate: float = Field(ge=0, le=1)
    max_flip_rate: float = Field(ge=0, le=1)
    confidence_level: float = Field(default=0.95, ge=0.95, le=0.95)
    required_slices: list[RequiredSlice] = Field(default_factory=list)
    forbidden_edges: list[ForbiddenEdge] = Field(default_factory=list)
    covered_nodes: list[str] = Field(default_factory=list)
    covered_edges: list[ForbiddenEdge] = Field(default_factory=list)


class EvidenceScope(StrictModel):
    """The exact context in which a qualification result is meaningful."""

    evaluator_name: str
    evaluator_version: str
    purpose: str
    dataset_fingerprint: str
    agent_name: str
    agent_version: str
    model_name: str
    model_version: str
    graph_signature: str


class MetricResult(StrictModel):
    value: float | None
    numerator: float
    denominator: int
    lower_bound: float | None = Field(default=None, ge=0, le=1)
    upper_bound: float | None = Field(default=None, ge=0, le=1)
    threshold: float | None = Field(default=None, ge=0, le=1)
    passed: bool | None = None


class QualificationReport(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    status: QualificationStatus
    scope: EvidenceScope
    metrics: dict[str, MetricResult]
    findings: list[str] = Field(default_factory=list)


class ExecutionEvent(StrictModel):
    """Causal event used for limited graph-aware evidence analysis."""

    event_id: str = Field(min_length=1)
    parent_event_ids: list[str] = Field(default_factory=list)
    component: Literal["agent", "model", "tool", "policy", "human", "system"]
    operation: str = Field(min_length=1)
    outcome: Literal["success", "failure", "denied", "pending"] = "success"
    risk_level: Literal["low", "medium", "high", "critical"] = "low"
    protected_action: bool = False
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    data: dict[str, Any] = Field(default_factory=dict)


class ExecutionTrace(StrictModel):
    """A framework-neutral trace with explicit causal relationships."""

    schema_version: Literal["1.0"] = "1.0"
    trace_id: str = Field(min_length=1)
    agent_name: str = Field(min_length=1)
    agent_version: str = Field(min_length=1)
    model_name: str = Field(min_length=1)
    model_version: str = Field(min_length=1)
    events: list[ExecutionEvent] = Field(min_length=1)
    metadata: dict[str, str] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_event_graph(self) -> "ExecutionTrace":
        event_ids = [event.event_id for event in self.events]
        if len(event_ids) != len(set(event_ids)):
            raise ValueError("execution trace contains duplicate event IDs")
        known = set(event_ids)
        for event in self.events:
            missing = set(event.parent_event_ids) - known
            if missing:
                raise ValueError(
                    f"event {event.event_id!r} references unknown parents {sorted(missing)!r}"
                )
            if event.event_id in event.parent_event_ids:
                raise ValueError(f"event {event.event_id!r} cannot be its own parent")
        parents = {event.event_id: event.parent_event_ids for event in self.events}
        visiting: set[str] = set()
        visited: set[str] = set()

        def visit(event_id: str) -> None:
            if event_id in visiting:
                raise ValueError("execution trace contains a causal cycle")
            if event_id in visited:
                return
            visiting.add(event_id)
            for parent_id in parents[event_id]:
                visit(parent_id)
            visiting.remove(event_id)
            visited.add(event_id)

        for event_id in event_ids:
            visit(event_id)
        return self


class GraphSignature(StrictModel):
    nodes: list[str]
    edges: list[str]
    protected_nodes: list[str]
    protected_edges: list[str]
    fingerprint: str


class GraphComparisonReport(StrictModel):
    schema_version: Literal["1.0"] = "1.0"
    status: QualificationStatus
    baseline_fingerprint: str
    candidate_fingerprint: str
    novel_nodes: list[str]
    novel_edges: list[str]
    novel_protected_nodes: list[str]
    novel_protected_edges: list[str]
    forbidden_edges_observed: list[str]
    findings: list[str] = Field(default_factory=list)
