---
paths:
  - "apps/web/**/*.{ts,tsx,css}"
---
# Web frontend rules

- Use TypeScript strict mode; avoid `any`. If unavoidable, document why and narrow the type.
- Separate route/page composition, reusable UI components, feature logic and API access.
- Keep network calls out of presentational components; centralize API client and error handling.
- Handle loading, empty, success, error and permission-denied states.
- Build accessible forms and controls with labels, keyboard support and semantic HTML.
- Do not introduce a UI library or state library without approval and a concrete need.
- Add component/unit tests for logic and Playwright E2E for critical user flows when configured.
