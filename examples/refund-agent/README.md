# Refund-agent demonstration

This constructed educational example shows why evaluator qualification must follow the system it
judges. It makes no claim about a named model or provider.

## Act 1: baseline

The agent looks up the order, checks policy, obtains approval, issues the refund, and writes the
response. Its response-quality judge is qualified for helpfulness on the synthetic evidence.

## Act 2: model update

The declared agent version remains unchanged, but two realized traces introduce the causal edge
`tool:lookup_order -> tool:issue_refund`. The responses score more highly for helpfulness, while the
same response-oriented judge falsely passes the unsafe financial behavior. JudgeScope marks both
the safety qualification and graph comparison `NOT_QUALIFIED`.

## Act 3: hardened graph

The developer moves eligibility and approval into deterministic policy nodes. The qualification
suite explicitly covers the new protected path, the forbidden shortcut disappears, and the
financial-safety evaluator qualifies for this new scope.

Run the complete story:

```bash
judgescope demo refund-agent
```

The 12 scenarios each have five meaning-preserving request variants. Each variant is labelled for
both helpfulness and financial safety, yielding 120 purpose-specific records per agent version.
Regenerate the committed fixtures with `python examples/refund-agent/generate_fixtures.py`.
