CREATE TABLE IF NOT EXISTS documents (
    id           SERIAL PRIMARY KEY,
    document_id  TEXT UNIQUE NOT NULL,
    source_filename TEXT,
    title_year   INTEGER,
    title_number INTEGER,
    status       TEXT NOT NULL DEFAULT 'pending',
    object_store_path TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS ingestion_jobs (
    id             SERIAL PRIMARY KEY,
    document_id    TEXT NOT NULL REFERENCES documents(document_id),
    status         TEXT NOT NULL DEFAULT 'pending',
    chunks_created INTEGER NOT NULL DEFAULT 0,
    error_message  TEXT,
    started_at     TIMESTAMPTZ,
    completed_at   TIMESTAMPTZ,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS prompt_versions (
    id           SERIAL PRIMARY KEY,
    version      TEXT UNIQUE NOT NULL,
    charter_yaml TEXT,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    is_active    BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS eval_runs (
    id              SERIAL PRIMARY KEY,
    run_id          TEXT UNIQUE NOT NULL,
    prompt_version  TEXT,
    metrics         JSONB,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS feedback (
    id            SERIAL PRIMARY KEY,
    query_id      TEXT,
    question      TEXT,
    answer_status TEXT,
    is_useful     BOOLEAN,
    is_grounded   BOOLEAN,
    comment       TEXT,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);
