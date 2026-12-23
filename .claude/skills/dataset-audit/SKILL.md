---
name: dataset-audit
description: Find, assess, document or prepare datasets for exercise recognition, repetition counting, pose estimation and exercise-form assessment. Use before downloading or training on any dataset.
---

# Dataset audit workflow

For each dataset, verify and record:
1. Official source and paper citation.
2. License, terms of use, redistribution and commercial/research restrictions.
3. Number of participants, sessions, videos/repetitions and exercises.
4. Modalities: RGB, depth, skeleton, motion capture; camera views and frame rates.
5. Annotation types: action labels, rep boundaries, correctness, error categories, expert scores.
6. Label definitions, annotator qualifications and inter-rater agreement if available.
7. Missing values, class imbalance, demographic/device/environment coverage and known bias.
8. File format, download size, checksums and preprocessing requirements.
9. Intended task and limitations; do not equate rehabilitation exercises with gym lifting without justification.
10. Subject-independent split strategy and leakage risks.

Never claim a dataset contains a label until verified from its official documentation or files. Never download restricted data without user approval. Update `research/datasets/DATASET_CATALOG.md`.
