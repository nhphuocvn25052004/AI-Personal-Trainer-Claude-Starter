-- name: CreateUser :one
INSERT INTO users (email, password_hash) VALUES ($1, $2) RETURNING id, role;

-- name: CreateProfile :exec
INSERT INTO profiles (user_id, display_name) VALUES ($1, $2);

-- name: GetCredentialsByEmail :one
SELECT id, role, password_hash FROM users WHERE email = $1;

-- name: GetPasswordHash :one
SELECT password_hash FROM users WHERE id = $1;

-- name: GetMe :one
SELECT u.id, u.email, u.role, p.display_name, p.height_cm, p.weight_kg, p.goal, u.created_at
FROM users u JOIN profiles p ON p.user_id = u.id
WHERE u.id = $1;

-- name: UpdateProfile :execrows
UPDATE profiles SET display_name = $2, height_cm = $3, weight_kg = $4, goal = $5, updated_at = now()
WHERE user_id = $1;

-- name: DeleteUser :exec
DELETE FROM users WHERE id = $1;

-- name: InsertRefreshToken :exec
INSERT INTO refresh_tokens (user_id, family_id, token_hash, expires_at) VALUES ($1, $2, $3, $4);

-- name: GetRefreshTokenForUpdate :one
SELECT t.user_id, t.family_id, t.expires_at, t.revoked_at, u.role
FROM refresh_tokens t JOIN users u ON u.id = t.user_id
WHERE t.token_hash = $1
FOR UPDATE OF t;

-- name: RevokeRefreshToken :exec
UPDATE refresh_tokens SET revoked_at = now() WHERE token_hash = $1;

-- name: RevokeRefreshFamily :exec
UPDATE refresh_tokens SET revoked_at = now() WHERE family_id = $1 AND revoked_at IS NULL;

-- name: RevokeRefreshFamilyByHash :exec
UPDATE refresh_tokens SET revoked_at = now()
WHERE family_id = (SELECT t.family_id FROM refresh_tokens t WHERE t.token_hash = $1) AND revoked_at IS NULL;

-- name: DeleteExpiredRefreshTokens :exec
DELETE FROM refresh_tokens WHERE user_id = $1 AND expires_at < now();
