# Governance and privacy

The repository contains synthetic ExampleTel and refund-agent data only. Cases, judgments, model
outputs, and traces are untrusted input. Strict schemas reject undeclared fields at trust
boundaries, and credentials are never accepted in configuration files.

Qualification is deliberately scoped. `QUALIFIED` does not mean safe, compliant, unbiased, or fit
for every use. It means the supplied evidence meets the named policy for the recorded evaluator,
purpose, dataset, agent, model, and graph fingerprints.

Before production use, integrations must add domain-appropriate redaction, access controls,
retention policies, content-safe report rendering, infrastructure error accounting, and human
review procedures. JudgeScope does not make legal or regulatory compliance claims.
