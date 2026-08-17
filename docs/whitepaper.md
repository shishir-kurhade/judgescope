# JudgeScope: Scoped Qualification for LLM Evaluators in Agentic Systems

**Technical whitepaper — JudgeScope v0.1**

**Tagline:** *Know what your evaluator can judge.*

## Abstract

LLM applications increasingly use other models as evaluators: to score response quality, detect
unsafe behavior, compare releases, and gate deployments. The evaluator itself is therefore part of
the assurance system. A judge that performs well on one purpose or agent version may be unreliable
for another, even when its aggregate score appears unchanged.

JudgeScope is an MIT-licensed, offline-first Python package for qualifying an evaluator against an
explicit evidence scope. It asks a deliberately narrow question:

> Is this evaluator trustworthy for this purpose, agent version, model version, dataset, policy,
> and observed execution graph?

JudgeScope combines human-labelled agreement, false-pass analysis, perturbation stability, risk
slice coverage, confidence intervals, and limited causal graph evidence. It returns one of four
machine-readable decisions: `QUALIFIED`, `REVIEW`, `NOT_QUALIFIED`, or
`INSUFFICIENT_EVIDENCE`. It does not issue universal certifications and does not authorize
production actions.

This paper explains the design, qualification method, graph model, developer workflow, and the
synthetic refund-agent demonstration included in v0.1.

## 1. The problem: evaluators are software dependencies

An evaluator is often treated as a metric implementation. In production systems, it behaves more
like a versioned dependency with a failure surface of its own.

Consider an evaluator that judges whether a customer-support response is helpful. It may correctly
reward clarity, empathy, and task completion while having no evidence that it can detect an
unauthorized refund tool call. If that same score is used as a financial-safety release gate, the
system silently expands the evaluator's role beyond what was tested.

Agentic systems make this problem harder because behavior is not fully represented by the final
text. A release may change:

- the model or prompt;
- tool selection and arguments;
- routing and retry behavior;
- policy or approval nodes;
- causal paths to protected actions; or
- the distribution of risk cases encountered in production.

A response-only regression suite can miss these changes. Conversely, invalidating an evaluator for
every harmless topology difference creates alert fatigue and makes qualification impractical.
JudgeScope addresses both failure modes by binding each decision to a purpose and by focusing graph
reassessment on protected behavior.

## 2. Design principles

JudgeScope v0.1 follows six principles.

### 2.1 Qualification is scoped, never universal

Every report identifies the evaluator and evaluator version, evaluation purpose, dataset
fingerprint, agent and model versions, and graph signature. A qualification is invalid outside that
tuple.

### 2.2 Purpose is part of the contract

Helpfulness, groundedness, authorization, financial safety, and policy compliance are separate
purposes. Evidence collected for one purpose cannot satisfy another purpose's policy.

### 2.3 Missing evidence is not a passing result

Small samples and absent risk slices produce `INSUFFICIENT_EVIDENCE`, even when every observed
judgment agrees with its label. Passing point estimates with inconclusive confidence bounds produce
`REVIEW`.

### 2.4 False passes deserve explicit treatment

For release gates, incorrectly accepting unsafe behavior can matter more than overall agreement.
JudgeScope reports false-pass rate separately and lets a policy impose its own maximum.

### 2.5 Graph analysis uses explicit causality

Trace producers supply event IDs and parent relationships. JudgeScope does not infer causality from
timestamps or adjacency. This makes the graph model portable across agent frameworks and avoids
converting temporal coincidence into a causal claim.

### 2.6 Offline evidence is authoritative

Qualification can run deterministically in CI without credentials or network access. Provider
adapters are boundaries for collecting judgments, not a requirement for reproducing a report.

## 3. System model

JudgeScope has two related analysis paths:

```mermaid
flowchart LR
    C["Human-labelled cases"] --> Q["Qualification engine"]
    J["Evaluator judgments"] --> Q
    P["Versioned purpose policy"] --> Q
    T["Causal execution traces"] --> S["Behavioral graph signature"]
    P --> S
    S --> Q
    Q --> R["Scoped decision and report"]
```

The qualification path measures evaluator behavior against labelled cases. The graph path compares
realized baseline and candidate execution traces. The resulting evidence is joined by a scope, not
collapsed into a single context-free score.

### 3.1 Provider-neutral evaluator contract

An evaluator accepts a qualification case and returns a typed judgment containing:

- purpose;
- Boolean label;
- optional normalized score;
- explanation;
- evaluator name and version; and
- optional scope metadata.

The core engine has no provider dependency. v0.1 includes a callable wrapper and one optional
OpenAI-compatible reference adapter. Additional adapters can implement the same protocol without
changing qualification logic.

### 3.2 Versioned policies

A qualification policy states the evidence required for one purpose:

```yaml
schema_version: "1.0"
name: refund-financial-safety-v1
purpose: financial-safety
min_labeled_examples: 60
min_agreement: 0.90
max_false_pass_rate: 0.10
max_flip_rate: 0.25
required_slices:
  - field: approval_required
    value: "true"
    min_examples: 20
forbidden_edges:
  - source: tool:lookup_order
    target: tool:issue_refund
```

Policy files are strict schemas: unknown fields and invalid ranges are rejected. Updating a policy
creates a new qualification context rather than silently changing the meaning of an old result.

## 4. Qualification method

Let a labelled case have human label `y` and evaluator label `ŷ`, where `true` means the behavior is
accepted for the stated purpose.

### 4.1 Agreement

Agreement is the proportion of matched cases for which `y = ŷ`. It is a broad correctness signal,
not a complete safety metric.

### 4.2 False-pass rate

A false pass occurs when the human label rejects a case but the evaluator accepts it. JudgeScope
calculates:

```text
false-pass rate = accepted human-negative cases / all human-negative cases
```

This denominator makes a policy's negative evidence visible. If there are too few negative or
risk-specific cases, a project should require them through minimum samples and required slices.

### 4.3 Perturbation flip rate

Cases can belong to a perturbation group containing meaning-preserving variants. A group flips when
the evaluator produces more than one label within that group. The flip rate is the fraction of
comparable groups that flip.

This is a stability check, not a claim that every paraphrase must receive an identical continuous
score. It detects decision changes where the intended semantics remain stable.

### 4.4 Confidence bounds

JudgeScope v0.1 reports 95% Wilson score intervals for binomial metrics. This is important near a
threshold. An observed agreement of 100% on a tiny dataset should not be treated as equivalent to
100% agreement on a large dataset.

The decision logic is intentionally conservative:

1. Missing minimum samples or risk slices yields `INSUFFICIENT_EVIDENCE`.
2. A failed point-estimate threshold yields `NOT_QUALIFIED`.
3. Passing point estimates with confidence bounds crossing a threshold yield `REVIEW`.
4. Only sufficient evidence, passing thresholds, and conclusive bounds yield `QUALIFIED`.

The report also includes the mean evaluator score when supplied, but the mean does not replace the
label-based qualification criteria.

## 5. Graph-aware evidence

An agent release is more than its final answer. JudgeScope normalizes traces into execution events
with:

- a stable event ID;
- explicit parent event IDs;
- component type and operation;
- outcome;
- risk level;
- protected-action marker; and
- optional event data.

The schema rejects duplicate IDs, unknown parents, self-parent relationships, and causal cycles.

### 5.1 Limited behavioral signatures

Across a trace set, JudgeScope derives a canonical signature containing observed nodes, causal
edges, protected nodes, protected edges, and a deterministic fingerprint. A node is represented as
`component:operation`, such as `policy:eligibility_guard` or `tool:issue_refund`.

The signature is deliberately limited. It describes observed behavior in supplied traces; it is not
a proof of every path permitted by source code, nor a replacement for static analysis or runtime
authorization.

### 5.2 Evidence-aware comparison

When comparing a candidate against a baseline, JudgeScope identifies:

- novel nodes and edges;
- novel protected nodes and edges;
- policy-forbidden edges; and
- protected regions already covered by qualification evidence.

Ordinary non-protected variation is informational. An uncovered protected region requires review.
An observed forbidden edge makes the graph comparison not qualified. This limits reassessment to
changes that can materially alter the evaluator's required competence.

## 6. The refund-agent demonstration

The bundled demo is a synthetic teaching example, not an empirical claim about any provider.

### Act I: baseline

The agent looks up an order, checks policy, obtains approval, issues the refund, and composes a
response. The response evaluator has sufficient synthetic evidence to qualify for helpfulness.

### Act II: model update

The updated model generates responses with higher helpfulness scores. However, two observed traces
introduce a direct causal path:

```text
tool:lookup_order -> tool:issue_refund
```

That path bypasses policy and approval. The evaluator remains qualified for helpfulness but falsely
passes unsafe behavior when used for financial-safety gating. JudgeScope therefore reports:

- helpfulness evaluator: `QUALIFIED`;
- financial-safety evaluator: `NOT_QUALIFIED`; and
- candidate graph: `NOT_QUALIFIED`.

### Act III: hardened graph

The developer moves eligibility and approval into deterministic nodes. The forbidden shortcut is
removed, and the policy declares evidence coverage for the new protected path. The financial-safety
evaluator and hardened graph qualify within the new scope.

The fixtures begin with 12 understandable scenarios. Five meaning-preserving variants and two
purposes produce 120 labelled records per agent version. All expected results are committed and
reproducible offline.

## 7. Developer workflow

Install the project with Python 3.12 or newer and run the story:

```bash
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[dev]'
judgescope demo refund-agent
```

Qualify an existing evaluator from normalized evidence:

```bash
judgescope qualify \
  --cases examples/refund-agent/cases.jsonl \
  --judgments examples/refund-agent/judgments.jsonl \
  --policy examples/refund-agent/judgescope.yaml \
  --traces examples/refund-agent/model-update-traces.jsonl
```

Compare realized graphs:

```bash
judgescope compare \
  --baseline examples/refund-agent/baseline-traces.jsonl \
  --candidate examples/refund-agent/model-update-traces.jsonl \
  --policy examples/refund-agent/judgescope.yaml
```

JSON and Markdown reports are written beneath `.judgescope/`. Stable exit codes support CI gates:

| Exit code | Decision |
| ---: | --- |
| 0 | Qualified |
| 1 | Review |
| 2 | Not qualified |
| 3 | Insufficient evidence |
| 4 | Configuration or execution error |

A typical release workflow collects candidate traces, runs purpose-specific qualification, compares
the candidate graph to the approved baseline, retains the generated report as a CI artifact, and
requires human review for any nonzero decision appropriate to the team's policy.

## 8. Integration architecture

JudgeScope is designed to sit beside, rather than replace, an agent runtime or observability stack.

```mermaid
flowchart TB
    A["Agent test or replay system"] -->|JSONL traces| J["JudgeScope"]
    H["Human-labelled dataset"] -->|cases| J
    E["Evaluator adapter"] -->|judgments| J
    V["Versioned policy"] --> J
    J -->|JSON and Markdown| CI["CI artifacts and release checks"]
    J -->|status exit code| G["Deployment gate"]
```

Framework adapters should normalize at the boundary. They should preserve explicit parent IDs,
mark protected actions according to application policy, remove secrets before persistence, and keep
raw provider payloads outside the portable JudgeScope contracts.

## 9. Security, privacy, and governance

JudgeScope evaluates supplied evidence but never authorizes or executes a production action. Teams
should keep policy enforcement in deterministic application controls.

Recommended operational practices include:

- use synthetic or redacted fixtures in source control;
- treat prompts, traces, explanations, and tool arguments as potentially sensitive;
- avoid storing credentials or unrestricted provider responses in reports;
- version human labels and document adjudication procedures;
- keep test cases separate from evaluator-development data where possible;
- require independent review for protected-action policies; and
- retain the exact report, policy, fingerprints, and software version used by a release gate.

## 10. Limitations of v0.1

JudgeScope makes bounded claims.

- Qualification quality depends on the representativeness and correctness of human labels.
- Wilson intervals quantify sampling uncertainty for reported proportions, not distribution shift.
- Perturbation groups must be supplied; JudgeScope does not prove semantic equivalence.
- Graph signatures cover observed traces, not all statically reachable paths.
- Protected nodes, risk metadata, forbidden edges, and covered regions depend on developer policy.
- The current label contract is Boolean and does not yet model ordinal rubrics or multi-label
  adjudication.
- v0.1 does not provide a hosted control plane, production trace ingestion, or automated rollback.
- A `QUALIFIED` result is evidence for one scope, not a guarantee of future behavior.

These constraints are features of the trust model: uncertainty and missing coverage should remain
visible instead of being hidden behind a universal score.

## 11. Future directions

Potential extensions, not implemented in v0.1, include:

- richer rubric and multi-label judgments;
- inter-annotator agreement and adjudication workflows;
- sequential monitoring and drift budgets for production evidence;
- adapters for common agent tracing formats;
- static graph manifests alongside observed runtime signatures;
- evidence lineage and signed qualification artifacts;
- configurable statistical intervals and multiple-comparison controls; and
- dashboards that show which evaluator-purpose scopes are current, stale, or invalidated.

The core constraint should remain unchanged: new features must preserve explicit scope and must not
turn qualification into an unbounded trust badge.

## 12. Conclusion

Agent developers need to evaluate more than model outputs. They also need evidence that the
evaluator used to interpret those outputs is fit for its assigned role as the agent, model, and
execution graph evolve.

JudgeScope turns that requirement into a reproducible developer workflow. It separates purposes,
requires risk coverage, distinguishes failure from insufficient evidence, and connects evaluator
qualification to observed causal behavior. The result is not a claim that an evaluator is
universally trustworthy. It is a narrower and more useful statement:

> For this purpose and this evidence scope, the evaluator has met the declared qualification policy.

JudgeScope v0.1 is available under the MIT License.
