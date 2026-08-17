# ADR 004: Qualification is scoped, never universal

**Status:** Accepted

Every qualification decision binds evaluator and version, purpose, dataset, agent, model, and graph
fingerprints. Passing one purpose cannot imply another. Small or missing risk slices return
`INSUFFICIENT_EVIDENCE`, while passing point estimates with inconclusive confidence bounds return
`REVIEW`.
