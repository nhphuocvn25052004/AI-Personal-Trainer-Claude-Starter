---
name: code-review
description: Review current changes or a Git diff for correctness, regressions, maintainability, security, tests and architecture compliance. Use before merging or committing.
---

# Code review workflow

- Read `git status` and inspect the complete diff; do not modify files during review unless asked.
- Prioritize findings by severity: blocker, high, medium, low.
- Cite exact file and line; explain impact and reproducible scenario.
- Check error paths, validation, authz, concurrency, migrations, privacy and backward compatibility.
- Check tests and whether they actually cover the changed behavior.
- Separate confirmed defects from questions or suggestions.
- Finish with a verdict: approve, approve with follow-ups, or request changes.
