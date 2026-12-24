# API Contracts

Nguồn chính thức là OpenAPI trong `packages/contracts/openapi/`. Sửa contract trước, code sau; không chép tay schema sang client.

| Nội dung | Quyết định |
|---|---|
| Đường dẫn và phiên bản | `/v1` cho endpoint nghiệp vụ; `/healthz`, `/readyz` không có phiên bản |
| Xác thực | Không có; API phục vụ một người dùng duy nhất ([ADR 0003](../architecture/decisions/0003-single-user-no-login.md)). Request ghi từ trang web khác bị từ chối với 403 `cross_origin` |
| Lỗi | `{"error": {"code", "message", "request_id", "fields"?}}`; client dựa vào `code` |
| Phân trang | `?cursor&limit`, trả `{items, next_cursor}`; `next_cursor` là `null` ở trang cuối |
| Buổi tập | Mỗi người chỉ có một buổi `in_progress`; buổi đã kết thúc không sửa được; mỗi kết quả phân tích chỉ lưu vào một hiệp |
| Phân tích video | `POST /v1/analyses` đồng bộ, multipart; bắt buộc `consent=true`; tối đa 60 giây và 50 MB; video không được lưu ([ADR 0002](../architecture/decisions/0002-synchronous-video-analysis.md)) |
| Kết quả AI | Có `pipeline_version`; thiếu dữ liệu thì trả `insufficient_data` kèm `reason`, không trả số liệu |

Chưa có: job bất đồng bộ, hủy phân tích đang chạy, `Idempotency-Key`. Gửi lại một video sau khi mất mạng có thể tạo hai kết quả.
