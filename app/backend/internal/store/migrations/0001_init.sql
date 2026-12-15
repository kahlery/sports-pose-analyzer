-- Carve initial schema.
CREATE EXTENSION IF NOT EXISTS pgcrypto;
CREATE EXTENSION IF NOT EXISTS citext;

CREATE TABLE IF NOT EXISTS users (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    email         citext UNIQUE NOT NULL,
    password_hash text NOT NULL,
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS videos (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id       uuid NOT NULL REFERENCES users (id) ON DELETE CASCADE,
    original_name text NOT NULL,
    stored_name   text NOT NULL,
    status        text NOT NULL DEFAULT 'uploaded'
                      CHECK (status IN ('uploaded', 'processing', 'done', 'error')),
    error         text,
    created_at    timestamptz NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS videos_user_created_idx
    ON videos (user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS analyses (
    id             uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    video_id       uuid NOT NULL UNIQUE REFERENCES videos (id) ON DELETE CASCADE,
    summary        jsonb NOT NULL,
    annotated_name text,
    fps            double precision,
    frames         int,
    created_at     timestamptz NOT NULL DEFAULT now()
);
