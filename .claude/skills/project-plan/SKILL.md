---
name: project-plan
description: Inspect the AI Personal Trainer repository and create or update a phased implementation plan. Use before starting a milestone, when scope is unclear, or when asked to plan project work.
---

# Project planning workflow

1. Read root `CLAUDE.md`, README and relevant architecture documents.
2. Inspect repository and `git status`; do not modify user work.
3. Restate the requested outcome and classify it as research, backend, web, mobile, AI, data, infra or cross-cutting.
4. Identify dependencies, prerequisites, assumptions, risks and out-of-scope work.
5. Break work into independently reviewable tasks. Each task must name:
   - outcome and acceptance criteria;
   - files/modules likely to change;
   - dependencies;
   - tests/verification;
   - migration/data/privacy impact.
6. Highlight decisions that require user approval.
7. Present the plan first. Do not implement until the user approves.
8. Update `docs/project/ROADMAP.md` only after approval.
