CREATE TABLE users (
    id            uuid PRIMARY KEY DEFAULT uuidv7(),
    email         text NOT NULL UNIQUE CHECK (email = lower(email) AND length(email) <= 254),
    password_hash text NOT NULL,
    role          text NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE profiles (
    user_id      uuid PRIMARY KEY REFERENCES users ON DELETE CASCADE,
    display_name text NOT NULL CHECK (length(display_name) BETWEEN 1 AND 80),
    height_cm    numeric(4, 1) CHECK (height_cm BETWEEN 50 AND 272),
    weight_kg    numeric(4, 1) CHECK (weight_kg BETWEEN 20 AND 500),
    goal         text CHECK (goal IN ('general_fitness', 'strength', 'muscle_gain', 'fat_loss')),
    updated_at   timestamptz NOT NULL DEFAULT now()
);

-- Chỉ lưu SHA-256 của refresh token. Các token xoay vòng từ một lần đăng nhập có chung family_id;
-- dùng lại token đã xoay sẽ thu hồi cả family.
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

CREATE TABLE exercises (
    id                 uuid PRIMARY KEY DEFAULT uuidv7(),
    slug               text NOT NULL UNIQUE CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    name               text NOT NULL,
    description        text NOT NULL,
    instructions       text[] NOT NULL DEFAULT '{}',
    muscle_groups      text[] NOT NULL DEFAULT '{}',
    analysis_supported boolean NOT NULL DEFAULT false,
    created_at         timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE workouts (
    id         uuid PRIMARY KEY DEFAULT uuidv7(),
    user_id    uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    name       text NOT NULL CHECK (length(name) BETWEEN 1 AND 120),
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX workouts_user_idx ON workouts (user_id, id DESC);

CREATE TABLE workout_exercises (
    workout_id  uuid NOT NULL REFERENCES workouts ON DELETE CASCADE,
    position    int NOT NULL CHECK (position > 0),
    exercise_id uuid NOT NULL REFERENCES exercises,
    target_sets int NOT NULL CHECK (target_sets BETWEEN 1 AND 20),
    target_reps int NOT NULL CHECK (target_reps BETWEEN 1 AND 200),
    PRIMARY KEY (workout_id, position)
);
CREATE INDEX workout_exercises_exercise_idx ON workout_exercises (exercise_id);

CREATE TABLE workout_sessions (
    id         uuid PRIMARY KEY DEFAULT uuidv7(),
    user_id    uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    workout_id uuid REFERENCES workouts ON DELETE SET NULL,
    status     text NOT NULL DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed', 'cancelled')),
    started_at timestamptz NOT NULL DEFAULT now(),
    ended_at   timestamptz,
    CHECK ((status = 'in_progress') = (ended_at IS NULL))
);
CREATE INDEX workout_sessions_user_idx ON workout_sessions (user_id, id DESC);
-- Mỗi người chỉ có một buổi tập đang diễn ra.
CREATE UNIQUE INDEX workout_sessions_one_active_idx ON workout_sessions (user_id) WHERE status = 'in_progress';

-- Chỉ lưu kết quả tóm tắt; video không được lưu.
CREATE TABLE analyses (
    id               uuid PRIMARY KEY DEFAULT uuidv7(),
    user_id          uuid NOT NULL REFERENCES users ON DELETE CASCADE,
    exercise_id      uuid NOT NULL REFERENCES exercises,
    status           text NOT NULL CHECK (status IN ('completed', 'insufficient_data')),
    pipeline_version text NOT NULL,
    rep_count        int NOT NULL CHECK (rep_count >= 0),
    mean_rom_deg     double precision,
    result           jsonb NOT NULL,
    created_at       timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX analyses_user_idx ON analyses (user_id, id DESC);
CREATE INDEX analyses_exercise_idx ON analyses (exercise_id);

CREATE TABLE session_sets (
    id           uuid PRIMARY KEY DEFAULT uuidv7(),
    session_id   uuid NOT NULL REFERENCES workout_sessions ON DELETE CASCADE,
    exercise_id  uuid NOT NULL REFERENCES exercises,
    analysis_id  uuid UNIQUE REFERENCES analyses ON DELETE SET NULL,
    set_number   int NOT NULL CHECK (set_number > 0),
    reps         int NOT NULL CHECK (reps BETWEEN 0 AND 1000),
    weight_kg    numeric(5, 2) CHECK (weight_kg BETWEEN 0 AND 999),
    performed_at timestamptz NOT NULL DEFAULT now(),
    UNIQUE (session_id, exercise_id, set_number)
);
CREATE INDEX session_sets_exercise_idx ON session_sets (exercise_id);
