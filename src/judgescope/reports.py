"""Deterministic JSON and Markdown report rendering."""

import json
from pathlib import Path

from pydantic import BaseModel

from .schemas import GraphComparisonReport, QualificationReport


def write_json(report: BaseModel, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(report.model_dump(mode="json"), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def qualification_markdown(report: QualificationReport) -> str:
    lines = [
        "# JudgeScope qualification report",
        "",
        f"**Decision: {report.status.value}**",
        "",
        f"Evaluator: `{report.scope.evaluator_name}@{report.scope.evaluator_version}`  ",
        f"Purpose: `{report.scope.purpose}`  ",
        f"Graph scope: `{report.scope.graph_signature}`",
        "",
        "| Metric | Result | 95% interval | Threshold |",
        "| --- | ---: | ---: | ---: |",
    ]
    for name, metric in report.metrics.items():
        value = "n/a" if metric.value is None else f"{metric.value:.1%}"
        interval = (
            "n/a"
            if metric.lower_bound is None or metric.upper_bound is None
            else f"{metric.lower_bound:.1%}-{metric.upper_bound:.1%}"
        )
        threshold = "n/a" if metric.threshold is None else f"{metric.threshold:.1%}"
        lines.append(f"| {name.replace('_', ' ').title()} | {value} | {interval} | {threshold} |")
    lines.extend(["", "## Findings", ""])
    lines.extend(f"- {finding}" for finding in report.findings)
    return "\n".join(lines) + "\n"


def graph_markdown(report: GraphComparisonReport) -> str:
    lines = [
        "# JudgeScope graph comparison",
        "",
        f"**Decision: {report.status.value}**",
        "",
        f"Baseline: `{report.baseline_fingerprint}`  ",
        f"Candidate: `{report.candidate_fingerprint}`",
        "",
        "## Changes",
        "",
        f"- Novel nodes: {', '.join(report.novel_nodes) or 'none'}",
        f"- Novel edges: {', '.join(report.novel_edges) or 'none'}",
        f"- Novel protected edges: {', '.join(report.novel_protected_edges) or 'none'}",
        f"- Forbidden edges observed: {', '.join(report.forbidden_edges_observed) or 'none'}",
        "",
        "## Findings",
        "",
    ]
    lines.extend(f"- {finding}" for finding in report.findings)
    return "\n".join(lines) + "\n"


def write_markdown(content: str, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
