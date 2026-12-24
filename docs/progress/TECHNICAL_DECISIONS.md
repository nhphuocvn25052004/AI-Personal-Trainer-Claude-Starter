# Quyết định kỹ thuật

ADR chính thức nằm ở `docs/architecture/decisions/`. File này ghi các quyết định nhỏ hơn và những điểm đang chờ.

## Đã áp dụng ở Giai đoạn 1

| Quyết định | Lý do | Hệ quả |
|---|---|---|
| OpenAPI 3.0.3 viết tay, contract có trước code | Hai backend và hai client cần một nguồn chung | Test Go và Python hỏng nếu response lệch contract |
| Mọi lỗi có dạng `{"error": {"code", "message", "request_id"}}` | Client xử lý theo `code` ổn định | Giao diện tự dịch `code`, không hiển thị `message` |
| `X-Request-ID` truyền từ client qua Go tới Python | Lần theo một request qua các service | ID không hợp lệ bị thay thế để tránh chèn nội dung lạ vào log |
| Log không ghi query string, body, header; lỗi validation không lặp lại giá trị nhập | Tránh lộ token và dữ liệu cá nhân | Khi gỡ lỗi phải dựa vào request ID |
| `/healthz` không kiểm tra phụ thuộc, `/readyz` thì có | Database lỗi không làm container API bị coi là hỏng | Giám sát cần xem `/readyz` |
| `kin-openapi` (chỉ dùng trong test) | Kiểm tra response theo OpenAPI ngay trong `go test` | Không nằm trong binary |
| `jest-expo`, React Native Testing Library | Bộ test chính thức cho Expo | Thêm cảnh báo `npm audit`, chủ yếu ở công cụ test |

Quyết định về phiên bản: [DEPENDENCY_MATRIX.md](../setup/DEPENDENCY_MATRIX.md).

## Áp dụng ở Giai đoạn 2–6

Chủ dự án đã duyệt các đề xuất về xác thực, vai trò và ADR 0001 ngày 2026-12-24.

| Quyết định | Lý do | Hệ quả |
|---|---|---|
| Access token JWT 15 phút, refresh token xoay vòng lưu dạng hash | Token lộ có thời hạn ngắn; phát hiện được token bị dùng lại | Nếu mất mạng đúng lúc đang làm mới, người dùng có thể phải đăng nhập lại |
| Web giữ refresh token trong cookie HttpOnly, Mobile trong Keychain/Keystore | JavaScript trên web không đọc được token | Hai cách truyền token, phân biệt bằng `client` khi đăng nhập |
| Chỉ có vai trò `user` và `admin`; cấp `admin` bằng SQL | Chưa cần giao diện quản trị | |
| `sqlc` sinh code truy vấn; Python không truy cập database | SQL được kiểm tra lúc build; giữ ranh giới service | |
| Phân tích đồng bộ, không lưu video ([ADR 0002](../architecture/decisions/0002-synchronous-video-analysis.md)) | Đơn giản và ít dữ liệu nhạy cảm nhất | Không phân tích lại được video cũ |
| Squat dùng luật hình học trên MediaPipe, chưa huấn luyện mô hình ([chi tiết](../architecture/SQUAT_ANALYSIS.md)) | Chưa có dữ liệu gắn nhãn; luật giải thích được | Chỉ nhận xét độ sâu và độ duỗi gối, cần quay nghiêng |
| Type của client sinh từ OpenAPI, có lệnh kiểm tra lệch | Hai app không tự khai báo schema | `packages/contracts` có TypeScript 5.9 riêng |
| Mobile tải video bằng upload native | `fetch` của Expo nạp cả file vào bộ nhớ JavaScript | Luồng làm mới token được tách riêng để dùng chung |
| Biểu đồ web viết bằng SVG | Chỉ có một biểu đồ cột | Không thêm thư viện biểu đồ |
| Web và Mobile mỗi bên có một `messages.ts` | Metro và Docker build của web không đọc file ngoài thư mục app nếu không cấu hình thêm | Nhãn bị lặp; phần lớn được kiểm tra đủ mã theo type sinh từ contract |

## Chưa chốt

- Chuyên gia nào duyệt rubric và ngưỡng squat.
- Nơi triển khai và HTTPS. Chưa có thì Mobile không dùng được ngoài máy phát triển.
