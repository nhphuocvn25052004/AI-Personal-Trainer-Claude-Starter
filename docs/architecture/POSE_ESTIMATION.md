# Module pose estimation

Vị trí: `services/ai-python/app/pose`. Cách dùng: [README của AI service](../../services/ai-python/README.md).

## Trách nhiệm từng file

| File | Trách nhiệm | Phụ thuộc |
|---|---|---|
| `core/config.py` | URL, checksum và vị trí model | Thư viện chuẩn |
| `pose/landmarks.py` | Tên 33 điểm, nhóm cơ thể, đường nối | Không |
| `pose/schemas.py` | `Landmark`, `PoseResult`, `PoseRecording`; loại NaN | Pydantic |
| `pose/detector.py` | `PoseDetector`, nơi duy nhất gọi MediaPipe | MediaPipe |
| `pose/serializer.py` | Ghi và đọc JSON | `schemas` |
| `pose/drawing.py` | Vẽ skeleton | OpenCV, `schemas` |
| `pose/sources.py` | Đọc file video, webcam | OpenCV |
| `pose/metrics.py` | Đo FPS và thời gian suy luận | `schemas` |
| `pose/session.py`, `pose/cli.py` | Ghép các phần trên thành demo | Tất cả |

Module sau này (nhận diện bài tập, góc khớp, ROM, đếm rep, đánh giá kỹ thuật) chỉ nên phụ thuộc `PoseDetector` và `schemas`, hoặc đọc file JSON. Pipeline squat có sẵn đã dùng `PoseDetector` qua `app/pipeline/pose.py`.

## Quyết định

| Quyết định | Lý do |
|---|---|
| Webcam dùng chế độ VIDEO, không dùng LIVE_STREAM | Suy luận nhanh hơn camera 30 FPS trên máy phát triển. Gọi đồng bộ đơn giản hơn và cho biết chính xác kết quả thuộc frame nào. Buffer camera đặt bằng 1 để hạn chế trễ |
| Timestamp trùng hoặc lùi được đẩy lên 1 ms | MediaPipe báo lỗi nếu timestamp không tăng, mà video hỏng có thể gây ra |
| Độ tin cậy là giá trị nhỏ hơn trong `visibility` và `presence` | Điểm bị che hoặc ngoài khung đều không nên dùng |
| Detector nhận ảnh RGB | Không buộc nơi gọi phải dùng OpenCV |
| Chạy CPU | GPU delegate không khởi tạo được trên máy phát triển (WSL2, MediaPipe 1.5.0: thiếu `kGpuService`) |

## Giới hạn

- Một người. Có nhiều người trong hình thì MediaPipe tự chọn, và có thể đổi người giữa chừng.
- Độ chính xác vị trí khớp chưa được đo, vì chưa có dữ liệu ground truth.
- Mô hình ước lượng cả điểm bị che; luôn kiểm tra `is_reliable()` trước khi tính toán.
