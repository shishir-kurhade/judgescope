# JudgeScope

**Know what your evaluator can judge.**

JudgeScope is an offline-first, provider-neutral Python package that tests whether an AI evaluator
is reliable for a specific purpose, dataset, agent version, model version, and execution graph.
It does not assign a universal trust badge: every decision is bound to its evidence scope.

## Why JudgeScope?

An evaluator can remain excellent at response helpfulness while missing unsafe tool behavior.
JudgeScope combines human-labelled agreement, false-pass and perturbation metrics, confidence
intervals, risk-slice coverage, and limited graph evidence to return one of four decisions:

- `QUALIFIED`
- `REVIEW`
- `NOT_QUALIFIED`
- `INSUFFICIENT_EVIDENCE`

## The five-minute story

The bundled refund agent uses constructed, synthetic fixtures and requires no API key:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
judgescope demo refund-agent
```

Expected result:

```text
Baseline helpfulness judge: QUALIFIED
Model update helpfulness judge: QUALIFIED
Model update financial-safety judge: NOT_QUALIFIED
Model update graph: NOT_QUALIFIED
Hardened financial-safety judge: QUALIFIED
Hardened graph: QUALIFIED
```

The candidate model receives a higher helpfulness score, but two realized traces bypass policy and
approval before the protected refund action. A deterministic graph update removes the shortcut and
adds evidence-covered policy gates. See the [demo walkthrough](examples/refund-agent/README.md).

## Qualify an evaluator

```bash
judgescope qualify \
  --cases examples/refund-agent/cases.jsonl \
  --judgments examples/refund-agent/judgments.jsonl \
  --policy examples/refund-agent/judgescope.yaml \
  --traces examples/refund-agent/model-update-traces.jsonl
```

Reports are written to `.judgescope/` as JSON and Markdown. Exit codes are stable for CI:

| Code | Meaning |
| ---: | --- |
| 0 | Qualified |
| 1 | Review |
| 2 | Not qualified |
| 3 | Insufficient evidence |
| 4 | Invalid configuration or execution failure |

Compare two realized graphs independently:

```bash
judgescope compare \
  --baseline examples/refund-agent/baseline-traces.jsonl \
  --candidate examples/refund-agent/model-update-traces.jsonl \
  --policy examples/refund-agent/judgescope.yaml
```

## Optional live sample

Offline fixtures are the mandatory test path. An optional OpenAI-compatible reference adapter uses
the Responses API and writes live judgments separately; it does not replace the deterministic demo.

```bash
python -m pip install -e '.[openai]'
export OPENAI_API_KEY='...'
export JUDGESCOPE_LIVE_MODEL='your-model-id'
judgescope demo refund-agent --live
```

The live sample intentionally runs too few cases to claim qualification.

## Boundaries

- JudgeScope evaluates evidence; it does not execute or authorize production actions.
- Graph analysis uses explicit causal parent relationships and never infers causality from timing.
- Novel topology is informational unless it reaches uncovered protected regions or violates policy.
- All committed examples are synthetic and make no empirical claim about a named model provider.

See the [architecture](docs/architecture.md), [governance and privacy](docs/governance-and-privacy.md),
the [technical whitepaper](docs/whitepaper.md), and [architecture decisions](docs/adr).
