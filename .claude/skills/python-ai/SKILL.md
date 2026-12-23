---
name: python-ai
description: Implement Python computer vision, pose estimation, feature extraction, inference APIs or ML pipeline code in services/ai-python. Use for AI/CV/ML implementation tasks.
---

# Python AI workflow

- Inspect Python version, environment manager, model/runtime and existing pipeline before adding dependencies.
- Separate video decode, frame sampling, pose estimation, keypoint normalization, feature extraction, temporal logic and model inference.
- Define input/output schemas and handle invalid video, missing frames, low confidence and occlusion.
- Build a simple baseline before introducing deep learning.
- Keep model artifacts and training data outside Git; version metadata and checksums.
- Add unit tests with synthetic keypoints and small permitted fixtures.
- Measure latency/FPS on a named device and input resolution; never generalize benchmark results.
- Document CPU/GPU fallback and model license.
