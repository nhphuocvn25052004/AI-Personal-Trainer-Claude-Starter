# ADR 0003: Một người dùng, không đăng nhập

- Status: Accepted (2026-12-24, chủ dự án duyệt). Thay thế các quyết định trước đó về JWT, refresh token và vai trò `admin`.
- Context: Chủ dự án muốn bỏ đăng ký và đăng nhập. Hồ sơ, giáo án, buổi tập và kết quả phân tích đều gắn với `user_id`.
- Decision: Database có đúng một dòng trong `users`, do migration 000003 tạo và ràng buộc bằng index `users_single_idx`. Go API tự gắn người dùng này vào mọi request. Bỏ endpoint thêm và sửa bài tập vì không còn quyền `admin`; danh mục bài tập thay đổi bằng migration. Request ghi từ trang web khác bị chặn bằng `http.CrossOriginProtection`.
- Rationale: Giữ cột `user_id` nên truy vấn không đổi, và thêm lại đăng nhập sau này không phải sửa các bảng dữ liệu.
- Consequences: Ai truy cập được port của Web hoặc API đều xem, sửa và xóa được toàn bộ dữ liệu. Vì vậy port chỉ mở trên `127.0.0.1`; **không đưa bản này ra mạng công cộng**. Contract thay đổi không tương thích ngược (0.4.0).
- Rollback: migration 000003 có `down`, giữ dữ liệu tập luyện nhưng không khôi phục được email, mật khẩu và phiên cũ. Code cũ lấy lại từ Git.
- Khi nào xem lại: có người dùng thứ hai, hoặc cần mở ứng dụng ra ngoài máy cá nhân.
