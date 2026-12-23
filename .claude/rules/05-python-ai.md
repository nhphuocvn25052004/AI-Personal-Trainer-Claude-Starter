---
paths:
  - "services/ai-python/**/*.py"
  - "research/**/*.py"
---
# Python AI rules

- Use type hints and small functions; separate data loading, preprocessing, features, models and evaluation.
- Fix random seeds where supported and record versions/configuration.
- Do not fit scalers, feature selectors or thresholds on validation/test data.
- Split by participant/subject to prevent identity leakage.
- Track missing keypoints, confidence and frame sampling policy.
- Use deterministic preprocessing where practical and version the pipeline.
- Add tests for malformed video, empty input, low-confidence joints and edge cases.
- Keep notebooks exploratory; production logic belongs in importable modules.
