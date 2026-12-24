# Tiến độ triển khai

Cập nhật: 2026-12-24. Các giai đoạn theo kế hoạch 6 bước của chủ dự án; `docs/project/ROADMAP.md` là bản nháp cũ hơn, chia 9 phase.

| Giai đoạn | Trạng thái |
|---|---|
| 1. Khởi tạo nền tảng | Xong |
| 2. Backend và Database | Xong |
| 3. AI Computer Vision | Chạy được với squat quay nghiêng; **chưa đo độ chính xác** trên dữ liệu độc lập |
| 4. Web frontend | Xong các màn hình yêu cầu |
| 5. Mobile | Đã gỡ code theo yêu cầu; bản cuối ở commit `a5f4fe7` |
| 6. Tích hợp và kiểm thử | Đạt trên Docker |

Kết quả đo thật: [TEST_RESULTS.md](TEST_RESULTS.md). Lệnh chạy: [INSTALLATION_GUIDE.md](../setup/INSTALLATION_GUIDE.md).

## Đã có

| Phần | Chức năng | Vị trí |
|---|---|---|
| Go API | Tài khoản, hồ sơ, xóa tài khoản, bài tập, kế hoạch tập, buổi tập, phân tích, tiến độ theo tuần | `services/api-go` |
| Database | 9 bảng, migration lên và xuống, 3 bài tập ban đầu | `services/api-go/db` |
| AI | Đếm rep, góc gối, hông và thân, biên độ; nhận xét độ sâu và độ duỗi gối; từ chối khi không đủ dữ liệu | `services/ai-python/app/pipeline` |
| Web | Đăng nhập, đăng ký, tổng quan, hồ sơ, bài tập, quay hoặc tải video, kết quả, buổi tập, lịch sử, tiến độ | `apps/web/src` |
| Contract | OpenAPI cho hai API, sinh type cho Web | `packages/contracts` |

Dependency thêm ở giai đoạn 2–5: `golang-jwt`, `x/crypto`, `openapi-typescript`, `openapi-fetch`. Lý do: [DEPENDENCY_MATRIX.md](../setup/DEPENDENCY_MATRIX.md).

## Hạn chế đã biết

- AI chỉ phân tích squat, một người, quay nghiêng. Không đánh giá gối chụm, nhấc gót, cong lưng dưới. Ngưỡng chưa được chuyên gia duyệt.
- Kế hoạch tập có API nhưng chưa có giao diện, vì không nằm trong danh sách màn hình được yêu cầu.
- Chưa có quên mật khẩu và xác minh email; cả hai cần dịch vụ gửi email.
- Giới hạn tần suất đăng nhập nằm ở nginx của web; gọi thẳng API thì không bị giới hạn. Cần xử lý trước khi mở API ra ngoài.

## Cần người dùng làm

1. `sudo apt install -y libgles2 ffmpeg` trên WSL, để test MediaPipe chạy được trên host.

## Việc tiếp theo

Thu thập video squat có gắn nhãn, có sự đồng ý và chia theo người, để đo sai số đếm rep trên dữ liệu chưa dùng khi chỉnh ngưỡng.
