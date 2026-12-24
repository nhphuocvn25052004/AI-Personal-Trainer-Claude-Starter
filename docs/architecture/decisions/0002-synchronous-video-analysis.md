# ADR 0002: Phân tích video đồng bộ, không lưu video

- Status: Accepted (2026-12-24; quyết định trong phạm vi chủ dự án ủy quyền, có thể xem lại)
- Context: Cần chọn đồng bộ hay bất đồng bộ, và có lưu video của người dùng hay không.
- Decision: Client tải lên một đoạn tối đa 60 giây và 50 MiB. Go chuyển tiếp tới Python và chờ kết quả (tối đa 150 giây). Chỉ lưu kết quả tóm tắt trong PostgreSQL. Video tồn tại trong file tạm trong lúc xử lý rồi bị xóa. Mỗi lần tải lên phải kèm xác nhận đồng ý.
- Rationale: Đo được khoảng 0,2 giây xử lý cho mỗi giây video trên CPU, nên 60 giây video mất khoảng 12 giây. Chưa cần hàng đợi hay object storage. Không lưu video giảm hẳn rủi ro riêng tư.
- Consequences: AI service xử lý một video mỗi lần; người đến sau chờ tối đa 20 giây rồi nhận lỗi thử lại. Không thể phân tích lại video cũ khi pipeline được cải tiến. Không có phản hồi theo thời gian thực trong lúc tập.
- Khi nào xem lại: có nhiều người dùng đồng thời, cần video dài hơn, hoặc chuyển pose estimation lên thiết bị để phản hồi trực tiếp.
