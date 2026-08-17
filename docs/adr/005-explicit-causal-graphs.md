# ADR 005: Build graph evidence only from explicit causality

**Status:** Accepted

Execution events identify their causal parents. JudgeScope does not infer edges from timestamp
ordering. Ordinary topology variation is informational; only forbidden or uncovered protected
regions affect a graph decision. The package intentionally does not implement orchestration,
authorization, or general graph storage.
