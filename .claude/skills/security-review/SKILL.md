---
name: security-review
description: Review authentication, authorization, secrets, uploads, camera/video privacy, API security and dependency risks. Use before exposing endpoints, handling personal media or releasing a build.
---

# Security review checklist

- Authentication and authorization on every protected resource; prevent IDOR.
- Validate file type by content, size limits, duration limits, rate limits and safe storage names.
- Scan/handle untrusted uploads safely; do not execute uploaded files.
- Protect secrets, tokens, signing keys and database credentials.
- Use TLS in deployment; secure cookies/token storage and CORS policy.
- Avoid logging personal data, raw frames, tokens or credentials.
- Define user consent, retention, access and deletion for video/media.
- Review dependency provenance, license and known vulnerabilities.
- Threat-model AI service endpoints, model files and resource exhaustion.
- Report severity, evidence, remediation and residual risk. Do not claim compliance certification.
