---
name: postgres-design
description: Design PostgreSQL schemas, indexes, constraints, migrations, queries and data retention for the AI Personal Trainer platform. Use for database changes.
---

# PostgreSQL workflow

- Inspect current schema and migration tool before proposing changes.
- Model entities and invariants explicitly; normalize by default, use JSONB only for genuinely variable payloads.
- Add primary keys, foreign keys, unique/check constraints and indexes based on query patterns.
- Use UTC timestamps and define deletion/retention behavior for user and video metadata.
- Keep large video/model artifacts in object storage, not PostgreSQL blobs, unless explicitly justified.
- Write forward and rollback strategy; assess lock/downtime and data backfill.
- Use parameterized queries and least-privilege DB roles.
- Test migration on a disposable database and verify rollback when feasible.
- Never run destructive production migration without explicit approval.
