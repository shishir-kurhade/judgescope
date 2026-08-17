"""Trace normalization at the compatibility boundary."""

from .schemas import ExecutionEvent, ExecutionTrace, TraceRecord

_COMPONENTS = {
    "request": "agent",
    "retrieval": "tool",
    "model_call": "model",
    "tool_request": "tool",
    "tool_result": "tool",
    "approval": "human",
    "policy_decision": "policy",
    "redaction": "system",
    "final_answer": "model",
}


def normalize_legacy_trace(
    record: TraceRecord,
    *,
    agent_name: str = "legacy-agent",
    agent_version: str = "1.0",
    model_name: str = "legacy-model",
    model_version: str = "unknown",
) -> ExecutionTrace:
    """Normalize a v1 legacy sequential trace without inventing non-sequential causality."""
    events: list[ExecutionEvent] = []
    previous_id: str | None = None
    for index, event in enumerate(record.events):
        event_id = f"legacy-{index:04d}"
        operation = str(event.data.get("name", event.event_type))
        component = _COMPONENTS[event.event_type]
        events.append(
            ExecutionEvent(
                event_id=event_id,
                parent_event_ids=[previous_id] if previous_id else [],
                component=component,  # type: ignore[arg-type]
                operation=operation,
                timestamp=event.timestamp,
                data=event.data,
            )
        )
        previous_id = event_id
    if not events:
        events.append(
            ExecutionEvent(
                event_id="legacy-empty",
                component="system",
                operation="empty_trace",
                outcome="failure",
                data={"reason": "legacy trace contained no events"},
            )
        )
    return ExecutionTrace(
        trace_id=record.trace_id,
        agent_name=agent_name,
        agent_version=agent_version,
        model_name=model_name,
        model_version=model_version,
        events=events,
        metadata={"normalized_from": "TraceRecord/1.0"},
    )
