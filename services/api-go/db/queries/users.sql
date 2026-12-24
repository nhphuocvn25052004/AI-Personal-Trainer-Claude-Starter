-- name: GetLocalUserID :one
-- The users table holds exactly one row (see migration 000003).
SELECT id FROM users;

-- name: GetMe :one
SELECT u.id, p.display_name, p.height_cm, p.weight_kg, p.goal, u.created_at
FROM users u JOIN profiles p ON p.user_id = u.id
WHERE u.id = $1;

-- name: UpdateProfile :execrows
UPDATE profiles SET display_name = $2, height_cm = $3, weight_kg = $4, goal = $5, updated_at = now()
WHERE user_id = $1;

-- name: DeleteAllData :exec
-- One statement, so either everything is erased or nothing is. session_sets go by cascade.
WITH deleted_sessions AS (DELETE FROM workout_sessions s WHERE s.user_id = $1),
     deleted_workouts AS (DELETE FROM workouts w WHERE w.user_id = $1),
     deleted_analyses AS (DELETE FROM analyses a WHERE a.user_id = $1)
UPDATE profiles p SET display_name = DEFAULT, height_cm = NULL, weight_kg = NULL, goal = NULL, updated_at = now()
WHERE p.user_id = $1;
