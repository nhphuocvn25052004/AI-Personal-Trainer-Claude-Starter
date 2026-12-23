---
paths:
  - "services/api-go/**/*.go"
  - "services/api-go/go.mod"
---
# Go backend rules

- Keep transport handlers thin; put business rules in application/use-case services.
- Separate domain, application, infrastructure and transport concerns without overengineering.
- Pass context.Context explicitly; do not store request context in structs.
- Handle errors explicitly; wrap with context and map to stable API error responses.
- Validate at the boundary; never trust client input.
- Use parameterized SQL; never concatenate untrusted input into SQL.
- Add unit tests for business rules and integration tests for persistence/API behavior.
- Run gofmt and relevant `go test ./...`; report actual output.
