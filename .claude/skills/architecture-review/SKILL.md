---
name: architecture-review
description: Review system architecture, module boundaries, dependencies, API contracts and proposed technical changes. Use for architecture decisions, refactors, new services or cross-platform integration.
---

# Architecture review

- Read current architecture docs and inspect the actual code; do not review an imagined system.
- Trace data flow from Web/Mobile to Go API, PostgreSQL and Python AI service.
- Check ownership boundaries: Go owns business workflows; Python owns ML/CV computation.
- Check contracts, auth, timeout, retry, idempotency, observability and failure behavior.
- Identify coupling, duplication, circular dependencies and premature abstraction.
- Compare at least two options for material decisions; explain trade-offs.
- Record accepted decisions as ADRs in `docs/architecture/decisions/`.
- Do not change architecture during a feature task without explicit approval.
