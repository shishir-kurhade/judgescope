"""Milestone 0 CLI: validate versioned datasets and traces."""

import argparse
from pathlib import Path

from .datasets import load_jsonl
from .schemas import TraceRecord


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="llm-eval")
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate = subparsers.add_parser("validate", help="Validate a JSONL evaluation dataset")
    validate.add_argument("dataset", type=Path)
    trace = subparsers.add_parser("validate-trace", help="Validate a trace JSON file")
    trace.add_argument("trace", type=Path)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "validate":
        cases = load_jsonl(args.dataset)
        print(f"validated {len(cases)} cases")
        return 0
    TraceRecord.model_validate_json(args.trace.read_text(encoding="utf-8"))
    print("validated trace")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
