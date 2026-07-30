# ADR 003: Make offline evaluation mandatory

**Status:** Accepted

CI uses deterministic fixtures and never requires provider credentials. Live smoke tests will be
opt-in because external model behavior, availability, and cost are not suitable PR prerequisites.

