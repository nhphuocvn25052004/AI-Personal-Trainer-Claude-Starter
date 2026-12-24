# Dataset Catalog

Chỉ điền thông tin sau khi xác minh từ trang chính thức, paper hoặc file dataset.

| Dataset | Official source / paper | License / terms | Participants | Exercises | Modalities | Labels | Limitations | Intended use |
|---|---|---|---:|---|---|---|---|---|
| UI-PRMD | To verify | To verify | To verify | To verify | To verify | To verify | Rehab domain; verify exact labels | Pose / movement quality baseline |
| KIMORE | To verify | To verify | To verify | To verify | To verify | To verify | Rehab domain; verify access terms | Quality assessment baseline |
| REHAB24-6 | To verify | To verify | To verify | To verify | To verify | To verify | Verify annotation schema and license | Exercise feedback research |
| Workout/Exercises Video (Kaggle) | [hasyimabdillah/workoutfitness-video](https://www.kaggle.com/datasets/hasyimabdillah/workoutfitness-video), v5 | CC BY-NC-SA 4.0; phần lớn từ YouTube, quyền gốc chưa rõ | Không ghi | 22 nhóm, 652 video | RGB | Tên thư mục bài tập | Không có mã người, ground truth khớp hay nhãn kỹ thuật ([kiểm tra](../experiments/2026-12-24-kaggle-pose-landmarker.md)) | Kiểm thử pose nội bộ |
| UL-RED | To verify | To verify | To verify | To verify | To verify | To verify | Verify repetition ground truth | Exercise movement analysis |

## Required audit fields
- Official URL, paper DOI/citation, access date.
- License, research/commercial use, redistribution restrictions.
- Participants, sessions, videos/repetitions, exercises.
- RGB/depth/skeleton/mocap, camera views, frame rate.
- Annotation schema and exact label definitions.
- Annotator expertise and agreement, if documented.
- Subject-independent train/validation/test split.
- Checksums, file format, size, preprocessing and known limitations.
