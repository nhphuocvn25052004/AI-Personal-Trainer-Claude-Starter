-- Bỏ đăng nhập: ứng dụng chỉ có đúng một người dùng cục bộ.
-- Nếu đang có nhiều hơn một tài khoản, lệnh tạo index sẽ lỗi thay vì tự chọn hoặc xóa dữ liệu của ai.
BEGIN;
CREATE UNIQUE INDEX users_single_idx ON users ((true));
DROP TABLE refresh_tokens;
ALTER TABLE users DROP COLUMN email, DROP COLUMN password_hash, DROP COLUMN role;
ALTER TABLE profiles ALTER COLUMN display_name SET DEFAULT 'Bạn';
INSERT INTO users DEFAULT VALUES ON CONFLICT DO NOTHING;
INSERT INTO profiles (user_id) SELECT id FROM users ON CONFLICT DO NOTHING;
COMMIT;
