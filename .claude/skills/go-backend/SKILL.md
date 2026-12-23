---
name: go-backend
description: Implement or modify Go backend APIs, business use cases, authentication, persistence and integrations in services/api-go. Use for Go server tasks.
---

# Go backend workflow

1. Inspect module layout, Go version, dependencies, router, config and existing tests.
2. Propose the smallest compatible change.
3. Keep handlers thin; use application services/use cases for workflows.
4. Validate DTOs at boundaries; use stable error response format.
5. Use context-aware DB calls, parameterized SQL, transactions for multi-step invariants.
6. Enforce authentication and authorization separately; never trust user IDs supplied by clients.
7. Add unit/integration tests and migration tests where relevant.
8. Run gofmt, `go vet ./...` if configured, and `go test ./...`.
9. Report commands and actual results. Do not claim tests passed if not run.
