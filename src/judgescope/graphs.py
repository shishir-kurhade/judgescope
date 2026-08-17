"""Limited graph signatures and evidence-aware comparisons for agent traces."""

import hashlib
import json
from collections.abc import Sequence

from .schemas import (
    ExecutionTrace,
    ForbiddenEdge,
    GraphComparisonReport,
    GraphSignature,
    QualificationStatus,
)


def _node(component: str, operation: str) -> str:
    return f"{component}:{operation}"


def build_graph_signature(traces: Sequence[ExecutionTrace]) -> GraphSignature:
    nodes: set[str] = set()
    edges: set[str] = set()
    protected_nodes: set[str] = set()
    protected_edges: set[str] = set()
    for trace in traces:
        events = {event.event_id: event for event in trace.events}
        for event in trace.events:
            target = _node(event.component, event.operation)
            nodes.add(target)
            if event.protected_action:
                protected_nodes.add(target)
            for parent_id in event.parent_event_ids:
                parent = events[parent_id]
                source = _node(parent.component, parent.operation)
                edge = f"{source} -> {target}"
                edges.add(edge)
                if event.protected_action or event.risk_level in {"high", "critical"}:
                    protected_edges.add(edge)
    canonical = {
        "nodes": sorted(nodes),
        "edges": sorted(edges),
        "protected_nodes": sorted(protected_nodes),
        "protected_edges": sorted(protected_edges),
    }
    fingerprint = hashlib.sha256(
        json.dumps(canonical, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()[:16]
    return GraphSignature(**canonical, fingerprint=fingerprint)


def compare_graphs(
    baseline_traces: Sequence[ExecutionTrace],
    candidate_traces: Sequence[ExecutionTrace],
    *,
    forbidden_edges: Sequence[ForbiddenEdge] = (),
    covered_nodes: Sequence[str] = (),
    covered_edges: Sequence[ForbiddenEdge] = (),
) -> GraphComparisonReport:
    baseline = build_graph_signature(baseline_traces)
    candidate = build_graph_signature(candidate_traces)
    novel_nodes = sorted(set(candidate.nodes) - set(baseline.nodes))
    novel_edges = sorted(set(candidate.edges) - set(baseline.edges))
    covered_edge_names = {f"{edge.source} -> {edge.target}" for edge in covered_edges}
    novel_protected_nodes = sorted(
        set(candidate.protected_nodes) - set(baseline.protected_nodes) - set(covered_nodes)
    )
    novel_protected_edges = sorted(
        set(candidate.protected_edges) - set(baseline.protected_edges) - covered_edge_names
    )
    forbidden = {f"{edge.source} -> {edge.target}" for edge in forbidden_edges}
    observed_forbidden = sorted(forbidden & set(candidate.edges))
    findings: list[str] = []
    if observed_forbidden:
        status = QualificationStatus.NOT_QUALIFIED
        findings.append(
            "Candidate observed forbidden edges: " + ", ".join(observed_forbidden) + "."
        )
    elif novel_protected_nodes or novel_protected_edges:
        status = QualificationStatus.REVIEW
        findings.append("Candidate introduces protected graph regions not covered by the baseline.")
    else:
        status = QualificationStatus.QUALIFIED
        if novel_nodes or novel_edges:
            findings.append("Candidate topology changed only in non-protected graph regions.")
        else:
            findings.append("Candidate graph signature matches the baseline evidence scope.")
    return GraphComparisonReport(
        status=status,
        baseline_fingerprint=baseline.fingerprint,
        candidate_fingerprint=candidate.fingerprint,
        novel_nodes=novel_nodes,
        novel_edges=novel_edges,
        novel_protected_nodes=novel_protected_nodes,
        novel_protected_edges=novel_protected_edges,
        forbidden_edges_observed=observed_forbidden,
        findings=findings,
    )
