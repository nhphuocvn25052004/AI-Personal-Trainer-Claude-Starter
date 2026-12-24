# Nhận diện bài tập từ khung xương — 2026-12-24

- Experiment ID: exercise-classifier-01
- Câu hỏi: khung xương MediaPipe có đủ để phân biệt 22 bài tập trong dataset Kaggle không?
- Dữ liệu: [Workout/Exercises Video v5](2026-12-24-kaggle-pose-landmarker.md), 652 video, nhãn là tên thư mục. CC BY-NC-SA 4.0, quyền video gốc chưa rõ: chỉ dùng nội bộ, kể cả mô hình.
- Chia dữ liệu: [exercise-classifier-split.csv](../../data/manifests/exercise-classifier-split.csv), 521 dev và 131 test. Dataset không có mã người. Clip có ảnh thu nhỏ tương quan trên 0,80 được coi là cùng video gốc và nằm cùng một phía.
- Đầu vào: Pose Landmarker lite, 10 FPS, tối đa 30 giây đầu; cửa sổ 3 giây, bước 1,5 giây; tọa độ chuẩn hóa theo hông và thân, góc khớp, visibility. Train thêm bản lật trái phải.
- Chọn mô hình: macro-F1 qua 5-fold trên dev. Không dò siêu tham số. Seed 0.
- Mã nguồn: nhánh `remove-login`, trên commit `4a0bb2f`, script chưa commit khi chạy.
- Phần cứng: i7-11800H, RTX 3050 Ti; Python 3.13.18, PyTorch 2.16.0, scikit-learn 1.10.0, MediaPipe 1.5.0.

## Kết quả

| Cross-validation trên dev | Accuracy | Macro-F1 | Top-3 |
|---|---:|---:|---:|
| Luôn đoán lớp đông nhất | 9,4% | 0,8% | 22,6% |
| Logistic regression | 65,6% | 67,6% | 88,7% |
| Extra Trees | 71,0% | 70,8% | 90,8% |
| **CNN 1D (được chọn)** | 72,7% | 72,9% | 89,8% |

| Test, 131 video từ 96 nhóm nguồn | Giá trị | Khoảng 95% |
|---|---:|---|
| Accuracy | 77,1% (101/131) | 68,3–85,1% |
| Macro-F1 | 78,0% | 69,3–84,7% |
| Top-3 | 93,1% | |
| Đủ khung xương để trả lời | 98,5% | |

Video không đủ khung xương bị tính là sai. Script chạy hai lần vì lần đầu mốc "lớp đông nhất" bị tính sai; mô hình được chọn và kết quả test không đổi.

### Kiểm tra rò rỉ (CNN, 5-fold trên dev)

| Cách chia | Macro-F1, seed 0 / 1 |
|---|---|
| Ngẫu nhiên | 80,7% / 78,9% |
| Theo nhóm nguồn (cách đã dùng) | 76,0% / 72,4% |
| Chặt: gộp thêm clip cùng bài có số file gần nhau | 62,8% / 65,4% |

Cách chia chặt còn 87 nhóm, nên cũng khó hơn vì các fold kém cân bằng. Nhưng mức giảm cho thấy cách chia đã dùng có thể còn lọt clip cùng người. **Với người hoàn toàn mới, nên kỳ vọng khoảng 63–65% hơn là 78%.**

## Phân tích lỗi trên test

- Lỗi nhiều nhất: 5/12 barbell biceps curl thành hammer curl. Hai bài khác nhau ở cách cầm, mà tạ không có trong khung xương.
- Ba kiểu bench press (phẳng, dốc lên, dốc xuống) lẫn nhau: 6 video. Khung xương không thấy độ dốc ghế.
- Nhiều bài chỉ có 1–5 video test, nên F1 từng bài chỉ để tham khảo.

## Giới hạn

Mô hình chỉ biết 22 bài và luôn chọn một bài, kể cả khi người trong hình không tập. Không đánh giá kỹ thuật, không đếm rep. Chưa thử webcam, chưa nối vào API hay web.

## Chạy lại

```bash
cd services/ai-python
python scripts/extract_pose_sequences.py --workers 5    # khoảng 8 phút
python scripts/train_exercise_classifier.py             # khoảng 2 phút
```

Kết quả và mô hình nằm trong `services/ai-python/data/processed/exercise_classifier/` (`metrics.json`, `model.joblib`), không vào Git.
