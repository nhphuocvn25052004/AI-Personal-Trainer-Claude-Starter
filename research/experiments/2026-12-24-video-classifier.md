# Nhận diện bài tập từ hình video (R3D-18) — 2026-12-24

- Experiment ID: video-classifier-01
- Câu hỏi: mô hình học trực tiếp từ hình có nhận diện 22 bài tập tốt hơn [mô hình khung xương](2026-12-24-exercise-classifier.md) không?
- Dữ liệu và cách chia: giống hệt thí nghiệm khung xương, [exercise-classifier-split.csv](../../data/manifests/exercise-classifier-split.csv), 521 dev và 131 test. Clip cùng video gốc nằm cùng một phía. CC BY-NC-SA 4.0, quyền video gốc chưa rõ: chỉ dùng nội bộ, kể cả mô hình.
- Đầu vào: 16 frame cách đều trong cả video, 128×128, cắt 112×112; khi train thì cắt và lật ngẫu nhiên.
- Mô hình: torchvision R3D-18, trọng số Kinetics-400, train lại toàn bộ. AdamW 1e-4, weight decay 1e-2, batch 8, seed 0. Không dò siêu tham số.
- Chọn số epoch: học trên fold 1–4, macro-F1 cao nhất trên fold 0 trong 15 epoch, được epoch 9 (85,5%). Mô hình cuối học lại trên toàn bộ dev với 9 epoch, chấm test một lần.
- Mã nguồn: `services/ai-python/scripts/train_video_classifier.py`, nhánh `remove-login`, trên commit `4a0bb2f`, chưa commit khi chạy.
- Phần cứng: Kaggle, Tesla T4; Python 3.13.16, PyTorch 2.11.0, torchvision 0.26.0, OpenCV 4.14.0.

## Kết quả trên test, 131 video từ 96 nhóm nguồn

| | R3D-18 (hình) | CNN 1D (khung xương) |
|---|---:|---:|
| Accuracy | **90,1%** (118/131) | 77,1% (101/131) |
| Khoảng 95% | 83,6–95,3% | 68,3–85,1% |
| Macro-F1 | **83,3%** | 78,0% |
| Khoảng 95% | 75,1–92,5% | 69,3–84,7% |
| Top-3 | 95,4% | 93,1% |

Chênh lệch accuracy là 13,0 điểm, khoảng 95% từ 3,2 đến 22,9 điểm (bootstrap theo nhóm nguồn). 27 video chỉ R3D-18 đúng, 10 video chỉ khung xương đúng, 3 video cả hai sai. Khoảng tin cậy macro-F1 của hai mô hình chồng nhau nhiều.

- R3D-18 hơn rõ ở barbell biceps curl (12/12 so với 6/12), incline bench press (7/7 so với 2/7), bench press (11/12 so với 7/12) và tricep pushdown (10/10 so với 6/10).
- Khung xương hơn ở chest fly machine (6/6 so với 4/6), leg raises (4/4 so với 2/4), và các lớp chỉ có 1–3 video: plank, decline bench press, romanian deadlift.
- Squat: cả hai đúng 4/5.

## Lần chạy trước bằng cách chia ngẫu nhiên

Notebook gốc báo 95,4% trên 131 video kiểm tra, nhưng khoảng 55 video trong đó cùng nguồn với tập học và epoch tốt nhất được chọn trên chính tập này. Không dùng số đó làm kết quả. Hai lần chạy còn khác tập kiểm tra và cách chọn epoch, nên không quy toàn bộ mức giảm cho rò rỉ.

## Giới hạn

- Mô hình thấy cả phòng tập, máy tập và chữ trên hình, nên có thể dựa vào bối cảnh thay vì động tác. Chưa đo.
- Nhóm nguồn suy ra từ độ giống của hình, không phải danh tính người. Kiểm tra chia chặt hơn ở thí nghiệm khung xương làm điểm giảm mạnh; chưa làm cho mô hình này. Chưa biết kết quả với người và phòng hoàn toàn mới.
- Một seed. Nhiều lớp chỉ có 1–5 video test.
- Luôn chọn một trong 22 bài. Không đánh giá kỹ thuật, không đếm rep. Chưa đo tốc độ, chưa thử webcam, chưa nối vào API hay web.

## Chạy lại

```bash
cd services/ai-python
python scripts/train_video_classifier.py --videos data/external/kaggle_workout/extracted --output data/processed/video_classifier
```

Đầu ra: `best.pt` (SHA-256 `46f860825e61671ddceb5b7bc3c082877bab10b9f3f36ad6625b4e07e7d2675b`) và `report.json` có cấu hình, từng epoch, xác suất test. Không vào Git.
