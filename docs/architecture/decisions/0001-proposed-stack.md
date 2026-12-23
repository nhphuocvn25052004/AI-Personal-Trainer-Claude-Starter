# ADR 0001: Proposed technology stack

- Status: Proposed — requires project owner approval
- Context: Cross-platform AI fitness product with research-grade CV/ML.
- Decision proposal: React + TypeScript + Vite for Web; React Native + Expo for Mobile; Go for API/business logic; Python for CV/ML; PostgreSQL for relational data; Docker for local reproducibility.
- Rationale: Clear separation between product backend and ML ecosystem; TypeScript across clients; Go for API services; Python for common CV/ML tooling.
- Consequences: Two frontend runtimes and two backend languages increase operational complexity. Shared contracts and clear service boundaries are mandatory.
- Alternatives to assess: single React Native Web app; Python-only backend; managed inference/on-device inference.
- Approval: Pending.
