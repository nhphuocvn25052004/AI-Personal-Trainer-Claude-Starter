---
name: test-strategy
description: Create or implement unit, integration, API contract, E2E, database and AI evaluation tests. Use when adding features, fixing bugs or preparing CI.
---

# Test strategy

- Map tests to acceptance criteria and risk; do not test only implementation details.
- Backend: unit tests for use cases, integration tests for DB/repositories, API contract tests.
- Web/Mobile: component tests for state/logic and E2E for critical user journeys.
- AI: deterministic synthetic-keypoint tests, corrupted video, occlusion, low confidence, camera angle and edge cases.
- Database: migration, constraints, transaction and isolation tests.
- Use isolated test data and explicit fixture IDs; never rely on production data.
- Ensure test users/data are reset safely and tests are repeatable.
- Run targeted tests first, then relevant full suite.
- Report skipped tests and environment blockers transparently.
