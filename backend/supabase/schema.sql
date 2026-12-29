-- =============================================================================
-- SahayAI PostgreSQL / Supabase Schema
-- Run this in Supabase Dashboard -> SQL Editor (optional: the FastAPI app also
-- runs CREATE TABLE IF NOT EXISTS automatically when DATABASE_URL is set).
-- =============================================================================

CREATE TABLE IF NOT EXISTS users (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'citizen',
    citizen_group TEXT,
    domicile TEXT,
    course TEXT,
    income INTEGER,
    marks DOUBLE PRECISION,
    age INTEGER,
    gender TEXT,
    category TEXT,
    occupation TEXT,
    is_disabled INTEGER,
    land_acres DOUBLE PRECISION,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS schemes (
    id TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'published',
    data_json TEXT NOT NULL,
    reviewed_by TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    published_at TEXT
);

CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    domain TEXT NOT NULL UNIQUE,
    label TEXT DEFAULT '',
    method TEXT NOT NULL DEFAULT 'manual',
    trust_level TEXT NOT NULL DEFAULT 'official',
    status TEXT NOT NULL DEFAULT 'active',
    last_checked TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS policy_changes (
    id TEXT PRIMARY KEY,
    scheme_id TEXT,
    title TEXT NOT NULL,
    summary TEXT NOT NULL,
    source_url TEXT,
    raw_text TEXT,
    extracted_json TEXT,
    status TEXT NOT NULL DEFAULT 'pending',
    submitted_by TEXT,
    reviewed_by TEXT,
    review_note TEXT,
    created_at TEXT NOT NULL,
    reviewed_at TEXT
);

CREATE TABLE IF NOT EXISTS audit_log (
    id TEXT PRIMARY KEY,
    action TEXT NOT NULL,
    entity_type TEXT DEFAULT '',
    entity_id TEXT DEFAULT '',
    actor TEXT NOT NULL,
    details TEXT DEFAULT '',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS check_history (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    profile_json TEXT NOT NULL,
    likely_count INTEGER NOT NULL DEFAULT 0,
    need_info_count INTEGER NOT NULL DEFAULT 0,
    unlikely_count INTEGER NOT NULL DEFAULT 0,
    total_count INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS user_checklists (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    doc_key TEXT NOT NULL,
    label TEXT NOT NULL DEFAULT '',
    scheme_id TEXT NOT NULL DEFAULT '',
    checked INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (user_id, doc_key)
);

CREATE TABLE IF NOT EXISTS bookmarks (
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    scheme_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id, scheme_id)
);

CREATE TABLE IF NOT EXISTS chat_history (
    id TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role TEXT NOT NULL,
    status TEXT DEFAULT '',
    content TEXT NOT NULL,
    citations_json TEXT DEFAULT '[]',
    limitation TEXT DEFAULT '',
    provider TEXT DEFAULT '',
    lang TEXT DEFAULT 'hi',
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS exams (
    id TEXT PRIMARY KEY,
    status TEXT NOT NULL DEFAULT 'published',
    data_json TEXT NOT NULL,
    reviewed_by TEXT,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    published_at TEXT
);

-- Indexes
CREATE INDEX IF NOT EXISTS idx_schemes_status ON schemes (status);
CREATE INDEX IF NOT EXISTS idx_exams_status ON exams (status);
CREATE INDEX IF NOT EXISTS idx_policy_changes_status ON policy_changes (status);
CREATE INDEX IF NOT EXISTS idx_audit_log_created_at ON audit_log (created_at);
CREATE INDEX IF NOT EXISTS idx_check_history_user_id ON check_history (user_id);
CREATE INDEX IF NOT EXISTS idx_chat_history_user_id ON chat_history (user_id);

-- Security: enable Row Level Security on all tables so direct anon/publishable
-- client access is blocked by default. Backend connects via DATABASE_URL
-- (service/postgres role) or SUPABASE_SECRET_KEY / SUPABASE_SERVICE_ROLE_KEY.
ALTER TABLE users ENABLE ROW LEVEL SECURITY;
ALTER TABLE schemes ENABLE ROW LEVEL SECURITY;
ALTER TABLE exams ENABLE ROW LEVEL SECURITY;
ALTER TABLE sources ENABLE ROW LEVEL SECURITY;
ALTER TABLE policy_changes ENABLE ROW LEVEL SECURITY;
ALTER TABLE audit_log ENABLE ROW LEVEL SECURITY;
ALTER TABLE check_history ENABLE ROW LEVEL SECURITY;
ALTER TABLE user_checklists ENABLE ROW LEVEL SECURITY;
ALTER TABLE bookmarks ENABLE ROW LEVEL SECURITY;
ALTER TABLE chat_history ENABLE ROW LEVEL SECURITY;
