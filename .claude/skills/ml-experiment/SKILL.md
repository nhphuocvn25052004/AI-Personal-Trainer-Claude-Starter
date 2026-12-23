---
name: ml-experiment
description: Design, implement, run or report reproducible ML experiments for exercise recognition, repetition counting, pose quality or form assessment. Use for model comparisons and research evaluation.
---

# ML experiment protocol

1. State research question, hypothesis and baseline.
2. Define dataset version, inclusion criteria, labels and subject-independent split.
3. Freeze preprocessing and feature definitions before evaluation.
4. Choose task-specific metrics:
   - classification: macro-F1, per-class precision/recall, confusion matrix;
   - rep count: MAE, signed bias, overcount/undercount rate, incomplete-cycle errors;
   - quality/form: class-wise F1 and agreement with expert labels;
   - runtime: latency, FPS, memory and hardware details.
5. Tune only on training/validation; use test once for final reporting.
6. Record random seed, package versions, config, commit hash and artifact locations.
7. Include confidence intervals or repeated runs where practical.
8. Compare against a simple baseline and conduct ablations for key components.
9. Report failures, limitations and distribution shifts; never fabricate metrics.
10. Save a concise experiment record under `research/experiments/`.
