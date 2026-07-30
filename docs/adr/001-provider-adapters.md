# ADR 001: Normalize provider responses

**Status:** Accepted

Provider SDK objects must be translated into `NormalizedResponse` at the adapter boundary. This
keeps scoring, storage, and reporting portable and makes offline tests possible.

