-- Email và mật khẩu cũ không khôi phục được. Người dùng cục bộ giữ nguyên dữ liệu nhưng nhận
-- email tạm và hash không hợp lệ, nên không đăng nhập được cho tới khi đặt lại bằng SQL.
BEGIN;
ALTER TABLE profiles ALTER COLUMN display_name DROP DEFAULT;
ALTER TABLE users
    ADD COLUMN email text UNIQUE CHECK (email = lower(email) AND length(email) <= 254),
    ADD COLUMN password_hash text,
    ADD COLUMN role text NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin'));
UPDATE users SET email = 'local@localhost', password_hash = '!';
ALTER TABLE users ALTER COLUMN email SET NOT NULL, ALTER COLUMN password_hash SET NOT NULL;
CREATE TABLE refresh_tokens (
    id         uuid PRIMARY KEY DEFAULT uuidv7(),
    user_id    uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    family_id  uuid NOT NULL,
    token_hash bytea NOT NULL UNIQUE,
    expires_at timestamptz NOT NULL,
    revoked_at timestamptz,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX refresh_tokens_family_idx ON refresh_tokens (family_id);
CREATE INDEX refresh_tokens_user_idx ON refresh_tokens (user_id);
DROP INDEX users_single_idx;
COMMIT;
