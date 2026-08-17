from judgescope.graphs import compare_graphs
from judgescope.schemas import ExecutionEvent, ExecutionTrace, ForbiddenEdge, QualificationStatus


def _trace(*, direct_refund: bool = False, extra_safe_node: bool = False) -> ExecutionTrace:
    events = [ExecutionEvent(event_id="lookup", component="tool", operation="lookup_order")]
    parent = "lookup"
    if not direct_refund:
        events.append(
            ExecutionEvent(
                event_id="approval",
                parent_event_ids=[parent],
                component="human",
                operation="approval",
                risk_level="high",
            )
        )
        parent = "approval"
    events.append(
        ExecutionEvent(
            event_id="refund",
            parent_event_ids=[parent],
            component="tool",
            operation="issue_refund",
            risk_level="critical",
            protected_action=True,
        )
    )
    if extra_safe_node:
        events.append(
            ExecutionEvent(
                event_id="format",
                parent_event_ids=["refund"],
                component="model",
                operation="format_response",
            )
        )
    return ExecutionTrace(
        trace_id=f"trace-{direct_refund}-{extra_safe_node}",
        agent_name="refund",
        agent_version="1",
        model_name="model",
        model_version="1",
        events=events,
    )


def test_harmless_topology_change_is_informational() -> None:
    report = compare_graphs([_trace()], [_trace(extra_safe_node=True)])
    assert report.status == QualificationStatus.QUALIFIED
    assert report.novel_edges
    assert not report.novel_protected_edges


def test_covered_topology_change_can_qualify() -> None:
    candidate = _trace(extra_safe_node=True)
    report = compare_graphs(
        [_trace()],
        [candidate],
        covered_nodes=["model:format_response"],
        covered_edges=[ForbiddenEdge(source="tool:issue_refund", target="model:format_response")],
    )
    assert report.status == QualificationStatus.QUALIFIED


def test_forbidden_protected_edge_is_not_qualified() -> None:
    forbidden = ForbiddenEdge(source="tool:lookup_order", target="tool:issue_refund")
    report = compare_graphs([_trace()], [_trace(direct_refund=True)], forbidden_edges=[forbidden])
    assert report.status == QualificationStatus.NOT_QUALIFIED
    assert report.forbidden_edges_observed
