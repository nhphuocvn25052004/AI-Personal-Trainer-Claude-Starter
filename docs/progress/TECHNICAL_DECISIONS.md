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

Quyết định về phiên bản: [DEPENDENCY_MATRIX.md](../setup/DEPENDENCY_MATRIX.md).

## Áp dụng ở các giai đoạn sau

Chủ dự án đã duyệt các đề xuất về xác thực, vai trò và ADR 0001 ngày 2026-12-24; phần xác thực và vai trò sau đó được thay bằng ADR 0003.

| Quyết định | Lý do | Hệ quả |
|---|---|---|
| Một người dùng, không đăng nhập ([ADR 0003](../architecture/decisions/0003-single-user-no-login.md)) | Chủ dự án yêu cầu bỏ đăng nhập | Chỉ dùng trên máy cá nhân |
| `sqlc` sinh code truy vấn; Python không truy cập database | SQL được kiểm tra lúc build; giữ ranh giới service | |
| Phân tích đồng bộ, không lưu video ([ADR 0002](../architecture/decisions/0002-synchronous-video-analysis.md)) | Đơn giản và ít dữ liệu nhạy cảm nhất | Không phân tích lại được video cũ |
| Squat dùng luật hình học trên MediaPipe, chưa huấn luyện mô hình ([chi tiết](../architecture/SQUAT_ANALYSIS.md)) | Chưa có dữ liệu gắn nhãn; luật giải thích được | Chỉ nhận xét độ sâu và độ duỗi gối, cần quay nghiêng |
| Type của client sinh từ OpenAPI, có lệnh kiểm tra lệch | Web không tự khai báo schema | `packages/contracts` có TypeScript 5.9 riêng |
| `PoseDetector` là nơi duy nhất gọi MediaPipe; pipeline squat dùng lại ([chi tiết](../architecture/POSE_ESTIMATION.md)) | Tránh hai cách gọi song song | Kết quả squat không đổi, đã so từng giá trị trên 2 video |
| Model chuyển từ `models/` sang `data/models/`; tải bằng Python thay cho script shell | Một nơi quản lý cả ba model và checksum | Máy đã cài trước đây cần chạy lại script tải |
| Khung xương trực tiếp chạy trong trình duyệt ([ADR 0004](../architecture/decisions/0004-live-pose-in-browser.md)) | Hình camera không rời máy, không trễ mạng | Chỉ để căn vị trí; đếm rep vẫn ở Python |
| Giữ model Lite làm mặc định sau khi thử trên dataset Kaggle ([thí nghiệm](../../research/experiments/2026-12-24-kaggle-pose-landmarker.md)) | Tỉ lệ nhận diện gần bằng Full và Heavy, nhanh nhất | Heavy là ứng viên cho video đã quay, cần đo sai số khớp trước |
| Dataset Kaggle chỉ dùng nội bộ | CC BY-NC-SA 4.0, phần lớn lấy từ YouTube nên quyền gốc chưa rõ | Không commit, không đăng lại, không dùng thương mại |
| Biểu đồ web viết bằng SVG | Chỉ có một biểu đồ cột | Không thêm thư viện biểu đồ |

## Chưa chốt

- Chuyên gia nào duyệt rubric và ngưỡng squat.
- Nơi triển khai và HTTPS.
