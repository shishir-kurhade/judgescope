# Architecture

```mermaid
flowchart LR
  A[Human-labelled cases] --> Q[Qualification engine]
  J[Evaluator judgments] --> Q
  T[Explicit causal traces] --> G[Behavioral graph signature]
  P[Versioned purpose policy] --> Q
  P --> G
  G --> Q
  Q --> R[Scoped decision and evidence report]
```

JudgeScope has two bounded responsibilities:

1. Measure evaluator agreement, false passes, perturbation instability, evidence coverage, and
   confidence for exactly one purpose.
2. Detect whether a candidate execution graph introduces protected behavior outside the evidence
   scope or traverses a forbidden edge.

Provider objects normalize at adapter boundaries. Offline JSONL is authoritative in CI. Graph
signatures model only explicit causal relationships supplied by the trace producer; JudgeScope is
not an agent runtime, graph database, authorization service, or general observability backend.

Every qualification report includes fingerprints for the dataset and graph plus evaluator, agent,
model, and purpose identifiers. A report is invalid outside that scope.
