-- name: ListExercises :many
SELECT id, slug, name, description, instructions, muscle_groups, analysis_supported FROM exercises ORDER BY name;

-- name: GetExerciseBySlug :one
SELECT id, slug, name, description, instructions, muscle_groups, analysis_supported FROM exercises WHERE slug = $1;

-- name: CreateExercise :one
INSERT INTO exercises (slug, name, description, instructions, muscle_groups) VALUES ($1, $2, $3, $4, $5)
RETURNING id, slug, name, description, instructions, muscle_groups, analysis_supported;

-- name: UpdateExercise :one
UPDATE exercises SET name = $2, description = $3, instructions = $4, muscle_groups = $5 WHERE slug = $1
RETURNING id, slug, name, description, instructions, muscle_groups, analysis_supported;

-- name: CreateWorkout :one
INSERT INTO workouts (user_id, name) VALUES ($1, $2) RETURNING id;

-- name: UpdateWorkoutName :execrows
UPDATE workouts SET name = $3 WHERE id = $1 AND user_id = $2;

-- name: DeleteWorkout :execrows
DELETE FROM workouts WHERE id = $1 AND user_id = $2;

-- name: GetWorkout :one
SELECT id, name, created_at FROM workouts WHERE id = $1 AND user_id = $2;

-- name: ListWorkouts :many
SELECT w.id, w.name, w.created_at, count(we.position)::int AS exercise_count
FROM workouts w LEFT JOIN workout_exercises we ON we.workout_id = w.id
WHERE w.user_id = $1
GROUP BY w.id ORDER BY w.id DESC;

-- name: DeleteWorkoutExercises :exec
DELETE FROM workout_exercises WHERE workout_id = $1;

-- name: AddWorkoutExercise :exec
INSERT INTO workout_exercises (workout_id, position, exercise_id, target_sets, target_reps) VALUES ($1, $2, $3, $4, $5);

-- name: ListWorkoutExercises :many
SELECT we.position, we.exercise_id, e.slug AS exercise_slug, e.name AS exercise_name, we.target_sets, we.target_reps
FROM workout_exercises we JOIN exercises e ON e.id = we.exercise_id
WHERE we.workout_id = $1 ORDER BY we.position;

-- name: CreateSession :one
INSERT INTO workout_sessions (user_id, workout_id) VALUES ($1, $2) RETURNING id;

-- name: GetSession :one
SELECT s.id, s.workout_id, w.name AS workout_name, s.status, s.started_at, s.ended_at
FROM workout_sessions s LEFT JOIN workouts w ON w.id = s.workout_id
WHERE s.id = $1 AND s.user_id = $2;

-- name: LockSession :one
SELECT status FROM workout_sessions WHERE id = $1 AND user_id = $2 FOR UPDATE;

-- name: ListSessions :many
SELECT s.id, s.workout_id, w.name AS workout_name, s.status, s.started_at, s.ended_at,
       (SELECT count(*) FROM session_sets x WHERE x.session_id = s.id)::int AS set_count,
       (SELECT coalesce(sum(x.reps), 0) FROM session_sets x WHERE x.session_id = s.id)::int AS total_reps
FROM workout_sessions s LEFT JOIN workouts w ON w.id = s.workout_id
WHERE s.user_id = @user_id
  AND (sqlc.narg('cursor')::uuid IS NULL OR s.id < sqlc.narg('cursor')::uuid)
  AND (sqlc.narg('status')::text IS NULL OR s.status = sqlc.narg('status')::text)
ORDER BY s.id DESC LIMIT @row_limit;

-- name: EndSession :exec
UPDATE workout_sessions SET status = $2, ended_at = now() WHERE id = $1;

-- name: AddSet :one
INSERT INTO session_sets (session_id, exercise_id, analysis_id, reps, weight_kg, set_number)
SELECT @session_id, @exercise_id, @analysis_id, @reps, @weight_kg, coalesce(max(set_number), 0) + 1
FROM session_sets WHERE session_id = @session_id AND exercise_id = @exercise_id
RETURNING id;

-- name: DeleteSet :execrows
DELETE FROM session_sets WHERE id = $1 AND session_id = $2;

-- name: ListSets :many
SELECT s.id, s.exercise_id, e.slug AS exercise_slug, e.name AS exercise_name, s.analysis_id,
       s.set_number, s.reps, s.weight_kg, s.performed_at
FROM session_sets s JOIN exercises e ON e.id = s.exercise_id
WHERE s.session_id = $1 ORDER BY s.id;

-- name: CreateAnalysis :one
INSERT INTO analyses (user_id, exercise_id, status, pipeline_version, rep_count, mean_rom_deg, result) VALUES ($1, $2, $3, $4, $5, $6, $7) RETURNING id;

-- name: GetAnalysis :one
SELECT a.id, a.exercise_id, e.slug AS exercise_slug, e.name AS exercise_name, a.status, a.result, a.created_at,
       x.session_id AS session_id
FROM analyses a JOIN exercises e ON e.id = a.exercise_id
LEFT JOIN session_sets x ON x.analysis_id = a.id
WHERE a.id = $1 AND a.user_id = $2;

-- name: ListAnalyses :many
SELECT a.id, e.slug AS exercise_slug, e.name AS exercise_name, a.status, a.created_at, a.rep_count, a.mean_rom_deg
FROM analyses a JOIN exercises e ON e.id = a.exercise_id
WHERE a.user_id = @user_id
  AND (sqlc.narg('cursor')::uuid IS NULL OR a.id < sqlc.narg('cursor')::uuid)
ORDER BY a.id DESC LIMIT @row_limit;

-- name: DeleteAnalysis :execrows
DELETE FROM analyses WHERE id = $1 AND user_id = $2;

-- name: WeeklyProgress :many
-- Weeks start on Monday in the given time zone; weeks without training still return a zero row.
-- Keep this file ASCII: sqlc miscounts multibyte offsets.
SELECT to_char(w.week, 'YYYY-MM-DD')::text AS week_start,
       count(DISTINCT s.id)::int AS sessions,
       count(x.id)::int AS sets,
       coalesce(sum(x.reps), 0)::int AS reps,
       coalesce(sum(x.reps * x.weight_kg), 0)::float8 AS volume_kg
FROM (
    SELECT date_trunc('week', now() AT TIME ZONE sqlc.arg('tz')::text) - n * interval '1 week' AS week
    FROM generate_series(0, sqlc.arg('weeks')::int - 1) AS n
) w
LEFT JOIN workout_sessions s ON s.user_id = sqlc.arg('user_id') AND s.status = 'completed'
  AND date_trunc('week', s.started_at AT TIME ZONE sqlc.arg('tz')::text) = w.week
LEFT JOIN session_sets x ON x.session_id = s.id
GROUP BY w.week ORDER BY w.week;
