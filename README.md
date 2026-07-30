# LLM Evaluation and Governance Framework

A provider-neutral Python framework for connecting stakeholder-defined quality and safety
criteria to repeatable evaluations, reports, and release gates. The current release is the
verified **Milestone 0 foundation**, not the completed v1.0 framework.

## What problem does this solve?

Generative AI teams need evidence that an application is useful, grounded, safe, and economical
before release. This project will turn versioned datasets and application traces into reproducible
scores and governance decisions without coupling scorers to one model provider.

## What does the demonstration show?

Milestone 0 validates synthetic ExampleTel JSONL cases and provider-neutral traces. The default
path is local, deterministic, and requires no credentials or paid service.

## What are the main architectural decisions?

- Versioned Pydantic schemas reject unknown fields at trust boundaries.
- Provider responses normalize before evaluation logic sees them.
- Offline fixtures are the mandatory CI path; provider SDKs are optional extras.
- Evaluation and agent traces share a provider-neutral contract.

See [architecture](docs/architecture.md) and the records in [docs/adr](docs/adr).

## How do I run it offline?

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
llm-eval validate datasets/exampletel/cases.jsonl
pytest
```

## How do I run it with a provider?

Provider adapters arrive in Milestone 2. They will be optional and require the provider's API
credentials and billing. A ChatGPT subscription does not supply API credits, so no provider call
will be required for the offline demo or CI.

## How do I run tests and evaluations?

Run `ruff check .`, `ruff format --check .`, `mypy`, and `pytest`. The `validate` command is schema
validation only; the evaluation runner is Milestone 1.

## What are the security and privacy boundaries?

All committed data is synthetic. Unknown schema fields are rejected, credentials are never
accepted in configuration files, and provider-specific payloads do not enter the scorer contract.
See [governance and privacy](docs/governance-and-privacy.md).

## What is intentionally out of scope?

This milestone does not run models, score responses, generate reports, or claim compliance.
Those capabilities remain explicitly assigned to later milestones in the project specification.

