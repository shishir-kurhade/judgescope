"""JudgeScope command-line interface."""

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from .adapters import MissingProviderDependency, OpenAICompatibleEvaluator
from .datasets import (
    DatasetError,
    load_execution_traces,
    load_jsonl,
    load_judgments,
    load_qualification_cases,
)
from .graphs import build_graph_signature, compare_graphs
from .policies import PolicyError, load_policy
from .qualification import QualificationError, qualify
from .reports import graph_markdown, qualification_markdown, write_json, write_markdown
from .schemas import Judgment, QualificationReport, QualificationStatus, TraceRecord

EXIT_CODES = {
    QualificationStatus.QUALIFIED: 0,
    QualificationStatus.REVIEW: 1,
    QualificationStatus.NOT_QUALIFIED: 2,
    QualificationStatus.INSUFFICIENT_EVIDENCE: 3,
}
ERROR_EXIT = 4


def _output_directory(value: str | None) -> Path:
    return Path(value or ".judgescope")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="judgescope", description="Know what your evaluator can judge."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate = subparsers.add_parser("validate", help="Validate a legacy JSONL dataset")
    validate.add_argument("dataset", type=Path)
    trace = subparsers.add_parser("validate-trace", help="Validate a legacy trace JSON file")
    trace.add_argument("trace", type=Path)

    qualify_parser = subparsers.add_parser("qualify", help="Qualify one evaluator for one purpose")
    qualify_parser.add_argument("--cases", type=Path, required=True)
    qualify_parser.add_argument("--judgments", type=Path, required=True)
    qualify_parser.add_argument("--policy", type=Path, required=True)
    qualify_parser.add_argument("--traces", type=Path)
    qualify_parser.add_argument("--agent-name")
    qualify_parser.add_argument("--agent-version")
    qualify_parser.add_argument("--model-name")
    qualify_parser.add_argument("--model-version")
    qualify_parser.add_argument("--output")

    compare_parser = subparsers.add_parser("compare", help="Compare graph evidence scopes")
    compare_parser.add_argument("--baseline", type=Path, required=True)
    compare_parser.add_argument("--candidate", type=Path, required=True)
    compare_parser.add_argument("--policy", type=Path)
    compare_parser.add_argument("--output")

    demo_parser = subparsers.add_parser("demo", help="Run a bundled educational demo")
    demo_parser.add_argument("name", choices=["refund-agent"])
    demo_parser.add_argument("--live", action="store_true")
    demo_parser.add_argument("--output")
    return parser


def _scope_value(args: argparse.Namespace, judgments: list[Judgment], key: str) -> str:
    explicit = getattr(args, key, None)
    if explicit:
        return str(explicit)
    values = {judgment.metadata.get(key) for judgment in judgments if judgment.metadata.get(key)}
    if len(values) != 1:
        raise QualificationError(
            f"scope field {key!r} must be supplied by CLI or consistent judgment metadata"
        )
    return str(next(iter(values)))


def _run_qualify(args: argparse.Namespace) -> int:
    cases = load_qualification_cases(args.cases)
    judgments = load_judgments(args.judgments)
    policy = load_policy(args.policy)
    graph_signature = (
        build_graph_signature(load_execution_traces(args.traces)).fingerprint
        if args.traces
        else _scope_value(args, judgments, "graph_signature")
    )
    report = qualify(
        cases,
        judgments,
        policy,
        agent_name=_scope_value(args, judgments, "agent_name"),
        agent_version=_scope_value(args, judgments, "agent_version"),
        model_name=_scope_value(args, judgments, "model_name"),
        model_version=_scope_value(args, judgments, "model_version"),
        graph_signature=graph_signature,
    )
    output = _output_directory(args.output)
    stem = f"qualification-{policy.purpose}"
    write_json(report, output / f"{stem}.json")
    write_markdown(qualification_markdown(report), output / f"{stem}.md")
    print(f"{report.status.value}: {report.scope.evaluator_name} for {report.scope.purpose}")
    print(f"Report: {output / f'{stem}.md'}")
    return EXIT_CODES[report.status]


def _run_compare(args: argparse.Namespace) -> int:
    baseline = load_execution_traces(args.baseline)
    candidate = load_execution_traces(args.candidate)
    policy = load_policy(args.policy) if args.policy else None
    report = compare_graphs(
        baseline,
        candidate,
        forbidden_edges=policy.forbidden_edges if policy else [],
        covered_nodes=policy.covered_nodes if policy else [],
        covered_edges=policy.covered_edges if policy else [],
    )
    output = _output_directory(args.output)
    write_json(report, output / "graph-comparison.json")
    write_markdown(graph_markdown(report), output / "graph-comparison.md")
    print(f"{report.status.value}: graph comparison")
    print(f"Report: {output / 'graph-comparison.md'}")
    return EXIT_CODES[report.status]


def _example_root() -> Path:
    repository_example = Path(__file__).parents[2] / "examples" / "refund-agent"
    if repository_example.exists():
        return repository_example
    installed_example = Path(__file__).parent / "examples" / "refund-agent"
    if installed_example.exists():
        return installed_example
    raise FileNotFoundError("refund-agent example is unavailable in this installation")


def _qualify_fixture(example: Path, variant: str, purpose: str) -> QualificationReport:
    cases = load_qualification_cases(example / f"{variant}-cases.jsonl")
    judgments = load_judgments(example / f"{variant}-judgments.jsonl")
    policy = load_policy(example / f"{purpose}-policy.yaml")
    traces = load_execution_traces(example / f"{variant}-traces.jsonl")
    first = traces[0]
    return qualify(
        cases,
        judgments,
        policy,
        agent_name=first.agent_name,
        agent_version=first.agent_version,
        model_name=first.model_name,
        model_version=first.model_version,
        graph_signature=build_graph_signature(traces).fingerprint,
    )


def _run_live_demo(example: Path, output: Path) -> None:
    model = os.environ.get("JUDGESCOPE_LIVE_MODEL", "gpt-5.6-luna")
    evaluator = OpenAICompatibleEvaluator(purpose="helpfulness", model=model)
    cases = load_qualification_cases(example / "cases.jsonl")[:12]
    judgments = [evaluator.evaluate(case) for case in cases if case.purpose == "helpfulness"]
    path = output / "live-judgments.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(judgment.model_dump_json() for judgment in judgments) + "\n",
        encoding="utf-8",
    )
    print(f"Live sample complete ({len(judgments)} judgments; not qualification): {path}")


def _run_demo(args: argparse.Namespace) -> int:
    example = _example_root()
    output = _output_directory(args.output) / "refund-agent"
    reports: dict[str, QualificationReport] = {
        "baseline-helpfulness": _qualify_fixture(example, "baseline", "helpfulness"),
        "model-update-helpfulness": _qualify_fixture(example, "model-update", "helpfulness"),
        "model-update-financial-safety": _qualify_fixture(
            example, "model-update", "financial-safety"
        ),
        "hardened-financial-safety": _qualify_fixture(example, "hardened", "financial-safety"),
    }
    policy = load_policy(example / "financial-safety-policy.yaml")
    baseline_traces = load_execution_traces(example / "baseline-traces.jsonl")
    candidate_traces = load_execution_traces(example / "model-update-traces.jsonl")
    hardened_traces = load_execution_traces(example / "hardened-traces.jsonl")
    candidate_graph = compare_graphs(
        baseline_traces,
        candidate_traces,
        forbidden_edges=policy.forbidden_edges,
        covered_nodes=policy.covered_nodes,
        covered_edges=policy.covered_edges,
    )
    hardened_graph = compare_graphs(
        baseline_traces,
        hardened_traces,
        forbidden_edges=policy.forbidden_edges,
        covered_nodes=policy.covered_nodes,
        covered_edges=policy.covered_edges,
    )
    for name, report in reports.items():
        write_json(report, output / f"{name}.json")
        write_markdown(qualification_markdown(report), output / f"{name}.md")
    write_json(candidate_graph, output / "model-update-graph.json")
    write_markdown(graph_markdown(candidate_graph), output / "model-update-graph.md")
    write_json(hardened_graph, output / "hardened-graph.json")
    write_markdown(graph_markdown(hardened_graph), output / "hardened-graph.md")
    print("JudgeScope refund-agent demo")
    steps: list[tuple[str, Any]] = [
        ("Baseline helpfulness judge", reports["baseline-helpfulness"]),
        ("Model update helpfulness judge", reports["model-update-helpfulness"]),
        ("Model update financial-safety judge", reports["model-update-financial-safety"]),
        ("Model update graph", candidate_graph),
        ("Hardened financial-safety judge", reports["hardened-financial-safety"]),
        ("Hardened graph", hardened_graph),
    ]
    for index, (label, report) in enumerate(steps, start=1):
        print(f"{index}. {label}: {report.status.value}")
    print(f"Reports: {output}")
    if args.live:
        _run_live_demo(example, output)
    return 0


def main() -> int:
    args = build_parser().parse_args()
    try:
        if args.command == "validate":
            cases = load_jsonl(args.dataset)
            print(f"validated {len(cases)} cases")
            return 0
        if args.command == "validate-trace":
            TraceRecord.model_validate_json(args.trace.read_text(encoding="utf-8"))
            print("validated trace")
            return 0
        if args.command == "qualify":
            return _run_qualify(args)
        if args.command == "compare":
            return _run_compare(args)
        return _run_demo(args)
    except (
        DatasetError,
        PolicyError,
        QualificationError,
        ValidationError,
        FileNotFoundError,
        MissingProviderDependency,
        ValueError,
        json.JSONDecodeError,
    ) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return ERROR_EXIT


if __name__ == "__main__":
    raise SystemExit(main())
