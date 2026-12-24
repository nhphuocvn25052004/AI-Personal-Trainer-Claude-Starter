# Test Strategy

## Go API
- Unit: use cases, validation, authorization rules.
- Integration: repository, transaction, migration, DB constraints.
- Contract: request/response schemas, status codes, error formats.
- Security: IDOR, role boundaries, upload validation, rate limits.

## Web
- Unit/component: hooks, forms, state transitions, error states.
- E2E: sign-in, profile, exercise selection, workout session, history.
- Camera: permission states, camera unavailable, recording interruption, network failure.

## Python AI
- Unit: keypoint geometry, temporal state machine, feature extraction.
- Robustness: missing joints, low confidence, occlusion, malformed video, short clips.
- Evaluation: fixed subject-independent test split; task-specific metrics.
- Performance: named hardware, resolution, frame rate, warm/cold latency.

## Test data rules
- Use explicit fixture IDs and isolated test DB/schema.
- Never test against production user data.
- Reset test state deterministically.
- Do not mix frames from one participant across train/test.
