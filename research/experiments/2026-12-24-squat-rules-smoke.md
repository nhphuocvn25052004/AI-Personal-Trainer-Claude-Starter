# Experiment Record

- Experiment ID: squat-rules-smoke-01
- Research question: Pipeline luật hình học có đếm được rep trên video thật không?
- Hypothesis: Đếm đúng với video quay nghiêng, từ chối video không đủ điều kiện.
- Task: Rep counting
- Dataset name/version: 6 video từ Wikimedia Commons; URL, license, checksum trong manifest
- Split manifest: `data/manifests/squat-smoke.csv` (tất cả là `dev`, **không có test set**)
- Commit hash: chưa commit tại thời điểm chạy
- Model / baseline: MediaPipe Pose Landmarker lite (float16, v1) + `squat-rules-0.1.0`
- Input modality and resolution: RGB, thu về cạnh dài 640 px, 15 frame/giây
- Preprocessing: median 3 frame, Savitzky-Golay cửa sổ 5 bậc 2
- Hyperparameters: hằng số trong `app/pipeline/squat.py`
- Random seed: không dùng ngẫu nhiên
- Hardware / runtime: i7-11800H, CPU, WSL2, Python 3.13, MediaPipe 1.5.0
- Metrics: MAE, đếm thừa, đếm thiếu, số lần từ chối

## Kết quả

| Video | Đếm tay | Hệ thống | Ghi chú |
|---|---:|---:|---|
| racked | 5 | 5 | |
| side | 6 | 6 | Lần chạy đầu ra 8, xem bên dưới |
| raise | 6 | 6 | |
| demo | 2 | từ chối | Quay chéo từ phía sau |
| goblet | 2 | từ chối | Tỉ lệ vai/thân 0,66, vượt ngưỡng 0,45 của góc nghiêng |
| wiki | không áp dụng | từ chối | Video dựng, nhiều cảnh cận |

Trên 3 video được đánh giá: MAE 0, không thừa, không thiếu. Thời gian xử lý khoảng 0,17–0,2 giây cho mỗi giây video.

- Error analysis: lần đầu, 2 động tác cúi nhặt và đặt tạ ở `side` bị đếm thành squat. Đã thêm điều kiện thân nghiêng tối đa 65° và test hồi quy.
- Limitations:
  - **Các con số này không phải độ chính xác của hệ thống.** Luật đã được sửa sau khi xem chính các video này, mẫu chỉ có 3 video và rất ít người tập.
  - Nhãn do một người (AI) đếm từ ảnh ghép, chưa có người thứ hai kiểm tra. Nhãn đếm được chốt trước khi chạy, nhưng việc coi `demo` và `goblet` là "phải từ chối" được ghi sau khi thấy kết quả.
  - Góc khớp chưa được so với phép đo chuẩn.
- Reproduction command: `cd services/ai-python && python -m scripts.evaluate_reps ../../data/manifests/squat-smoke.csv <thư mục video>`
- Artifact locations: không lưu video trong repo; tải lại từ URL trong manifest
- Date / author: 2026-12-24, Claude Code

Bước tiếp theo: thu thập video có consent từ nhiều người, chia theo người tập, giữ riêng test set và nhờ huấn luyện viên gán nhãn.
