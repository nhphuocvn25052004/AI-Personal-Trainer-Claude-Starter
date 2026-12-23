# System Overview

## Logical flow

```text
React Web / React Native Mobile
             |
          HTTPS
             |
       Go API Service -------- PostgreSQL
             |
       AI Service Contract
             |
       Python AI Service
             |
  Pose / Features / ML Models
             |
    Object Storage (media/artifacts)
```

## Ownership
- Client: presentation, camera interaction, user consent, local state.
- Go API: identity, access control, business workflows, persistence orchestration.
- Python AI: media processing, pose estimation, feature extraction, model inference/training.
- PostgreSQL: structured business and experiment metadata.
- Object storage: video and large model artifacts.

## Integration rules
- Define request/response schemas before implementing cross-service calls.
- Use request IDs, timeouts and bounded retries.
- Treat AI service as fallible; API must handle timeout/unavailable/invalid inference.
- Do not persist every frame as a relational row by default. Store compact summaries or artifacts according to an explicit retention policy.
- Choose synchronous vs asynchronous processing based on latency and video length; record decision in an ADR.
