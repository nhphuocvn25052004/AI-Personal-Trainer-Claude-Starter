# API Contracts — To be designed

Define contracts before cross-service implementation.

Minimum decisions:
- API base path and versioning.
- Authentication mechanism and token/session lifecycle.
- Standard error envelope and validation errors.
- Pagination, filtering and sorting.
- Workout session lifecycle and idempotency.
- AI inference request/response, model version and confidence fields.
- Media upload strategy, size/duration limits and consent metadata.
- Timeout, retry, async job status and cancellation semantics.

Prefer OpenAPI for Go-facing HTTP APIs and JSON Schema for cross-service payloads where useful. Do not duplicate schemas manually across clients.
