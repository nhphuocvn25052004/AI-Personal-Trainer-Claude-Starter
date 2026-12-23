---
name: release-check
description: Prepare a release readiness review for the AI Personal Trainer project, including builds, tests, migrations, privacy, model and deployment checks. Use before tagging or deployment.
---

# Release readiness

- Confirm scope, version, target environment and rollback plan.
- Check clean diff, branch, changelog and no secrets or restricted data in Git.
- Run format, lint, typecheck, unit/integration/E2E tests and builds available.
- Validate migration ordering and rollback; never execute production migration without approval.
- Verify API compatibility, environment variables, health checks and observability.
- Verify model artifact version, dataset provenance, evaluation report and runtime hardware assumptions.
- Check privacy/consent, upload limits, retention and deletion workflow.
- List blockers and residual risks. Do not deploy, tag, commit or push unless explicitly authorized.
