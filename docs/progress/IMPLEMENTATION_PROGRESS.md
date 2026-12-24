# Tiến độ triển khai

Cập nhật: 2026-12-24. Các giai đoạn theo kế hoạch của chủ dự án; `docs/project/ROADMAP.md` là bản nháp cũ hơn, chia 9 phase.

| Giai đoạn | Trạng thái |
|---|---|
| 1. Khởi tạo nền tảng | Xong |
| 2. Backend và Database | Xong |
| 3. AI Computer Vision | Chạy được với squat quay nghiêng; **chưa đo độ chính xác** trên dữ liệu độc lập |
| 4. Web frontend | Xong các màn hình yêu cầu |
| 5. Tích hợp và kiểm thử | Đạt trên Docker |

Kết quả đo thật: [TEST_RESULTS.md](TEST_RESULTS.md). Lệnh chạy: [INSTALLATION_GUIDE.md](../setup/INSTALLATION_GUIDE.md).

## Đã có

| Phần | Chức năng | Vị trí |
|---|---|---|
| Go API | Hồ sơ, xóa toàn bộ dữ liệu, bài tập, kế hoạch tập, buổi tập, phân tích, tiến độ theo tuần | `services/api-go` |
| Database | 8 bảng, migration lên và xuống, 3 bài tập ban đầu | `services/api-go/db` |
| AI | Đếm rep, góc gối, hông và thân, biên độ; nhận xét độ sâu và độ duỗi gối; từ chối khi không đủ dữ liệu | `services/ai-python/app/pipeline` |
| Pose estimation | Module MediaPipe Pose Landmarker dùng lại được: 33 điểm, vẽ skeleton, xuất JSON, đo tốc độ; demo video, webcam, so sánh model; đã thử trên 32 video Kaggle ([kết quả](../../research/experiments/2026-12-24-kaggle-pose-landmarker.md)). **Webcam chưa thử trên camera thật** | `services/ai-python/app/pose` ([README](../../services/ai-python/README.md)) |
| Web | Tổng quan, hồ sơ, bài tập, khung xương trực tiếp khi mở camera (**chưa thử trên camera thật**), quay hoặc tải video, kết quả, buổi tập, lịch sử, tiến độ | `apps/web/src` |
| Contract | OpenAPI cho hai API, sinh type cho Web | `packages/contracts` |

Dependency thêm ở giai đoạn 2–5: `openapi-typescript`, `openapi-fetch`. Lý do: [DEPENDENCY_MATRIX.md](../setup/DEPENDENCY_MATRIX.md).

## Hạn chế đã biết

- AI chỉ phân tích squat, một người, quay nghiêng. Không đánh giá gối chụm, nhấc gót, cong lưng dưới. Ngưỡng chưa được chuyên gia duyệt.
- Bộ phân tích squat nhạy với chất lượng nén: cùng một clip, bản gốc đếm 5 rep, bản nén lại sang MP4 (MPEG-4) bị từ chối vì "cần quay nghiêng". Có từ trước module pose, chưa sửa.
- Khung xương trực tiếp có thể bám nhầm vài giây khi người cúi gập (thấy trên video mẫu lúc nhặt tạ), dù trang báo đã thấy người.
- Pose sai khi người bị cắt khung hoặc bị tạ che, dù MediaPipe vẫn báo có người và độ tin cậy cao. Chưa đo sai số vị trí khớp vì không có ground truth.
- Kế hoạch tập có API nhưng chưa có giao diện, vì không nằm trong danh sách màn hình được yêu cầu.
- Không có đăng nhập: ai truy cập được port đều xem và xóa được dữ liệu, nên không mở ứng dụng ra mạng công cộng ([ADR 0003](../architecture/decisions/0003-single-user-no-login.md)).

## Cần người dùng làm

1. `sudo apt install -y libgles2 ffmpeg` trên WSL, để test MediaPipe chạy được trên host.
2. Chạy demo webcam trên Windows theo [README của AI service](../../services/ai-python/README.md), vì WSL không thấy webcam.
3. Gắn nhãn khớp cho 116 frame squat bằng `scripts/label_pose.py` ([hướng dẫn](../../services/ai-python/README.md#gắn-nhãn-khớp-bằng-tay)), để đo sai số vị trí của Lite, Full, Heavy.

## Việc tiếp theo

Thu thập video squat có gắn nhãn, có sự đồng ý và chia theo người, để đo sai số đếm rep trên dữ liệu chưa dùng khi chỉnh ngưỡng.
