#!/usr/bin/env bash
# Cài CLI phát triển Go (đã ghim phiên bản) vào services/api-go/bin (gitignored).
set -euo pipefail

export GOBIN="$(cd "$(dirname "$0")/../.." && pwd)/services/api-go/bin"
go install github.com/sqlc-dev/sqlc/cmd/sqlc@v1.31.1
go install -tags postgres github.com/golang-migrate/migrate/v4/cmd/migrate@v4.20.1
"$GOBIN/sqlc" version
