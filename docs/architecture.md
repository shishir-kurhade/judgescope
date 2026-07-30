# Architecture

```mermaid
flowchart LR
  A["Versioned config and JSONL"] --> B["Dataset validation"]
  B --> C["Adapter interface (Milestone 1+)"]
  C --> D["Normalized response"]
  D --> E["Scorers and gates (Milestone 1+)"]
  E --> F["Versioned reports (Milestone 2)"]
```

Milestone 0 establishes the stable schemas at the outer boundaries. Later modules may depend on
these contracts, but the contracts do not depend on any provider SDK.

