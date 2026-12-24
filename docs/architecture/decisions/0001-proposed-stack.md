# ADR 0001: Proposed technology stack

- Status: Accepted (2026-12-24, chủ dự án duyệt)
- Context: Web-based AI fitness product with research-grade CV/ML.
- Decision proposal: React + TypeScript + Vite for Web; Go for API/business logic; Python for CV/ML; PostgreSQL for relational data; Docker for local reproducibility.
- Rationale: Clear separation between product backend and ML ecosystem; TypeScript for the Web client; Go for API services; Python for common CV/ML tooling.
- Consequences: Two backend languages increase operational complexity. Shared contracts and clear service boundaries are mandatory.
- Alternatives to assess: Python-only backend; managed inference/on-device inference.
- Approval: 2026-12-24.
