"""Database schema for textingbot.

All CREATE TABLE IF NOT EXISTS statements for the 10 required tables.
Schema version tracking ensures migrations are applied exactly once.
"""

SCHEMA_SQL = """
-- Person identity (MEMO-07)
CREATE TABLE IF NOT EXISTS persons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,
    display_name TEXT,
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Username/display name to slug mapping (MEMO-07)
CREATE TABLE IF NOT EXISTS person_name_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    app_name TEXT NOT NULL,
    username TEXT NOT NULL,
    display_name TEXT,
    is_current INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_name_mappings_lookup
    ON person_name_mappings(app_name, username);

-- Contact management (allowlist/denylist)
CREATE TABLE IF NOT EXISTS contact_management (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL UNIQUE REFERENCES persons(slug),
    status TEXT NOT NULL CHECK(status IN ('allow', 'deny', 'pending')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Messages (MEMO-01)
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    app_name TEXT NOT NULL,
    content TEXT NOT NULL,
    direction TEXT NOT NULL CHECK(direction IN ('incoming', 'outgoing')),
    timestamp TEXT NOT NULL,
    source_agent TEXT,
    embedding F32_BLOB(1536),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_messages_person_ts
    ON messages(person_slug, timestamp);

-- Posts (MEMO-01)
CREATE TABLE IF NOT EXISTS posts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    app_name TEXT NOT NULL,
    content TEXT,
    media_refs TEXT,
    timestamp TEXT NOT NULL,
    embedding F32_BLOB(1536),
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Media references (MEMO-06)
CREATE TABLE IF NOT EXISTS media_refs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    filename TEXT NOT NULL,
    source_type TEXT NOT NULL CHECK(source_type IN ('message', 'post', 'profile')),
    source_id INTEGER,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Draft responses
CREATE TABLE IF NOT EXISTS drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    content TEXT NOT NULL,
    tone TEXT,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending', 'approved', 'edited', 'dismissed', 'sent')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    resolved_at TEXT
);

-- Agent state (TEXT-11)
CREATE TABLE IF NOT EXISTS agent_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_type TEXT NOT NULL UNIQUE CHECK(agent_type IN ('texting', 'device_control')),
    last_active_at TEXT NOT NULL DEFAULT (datetime('now')),
    metadata TEXT
);

-- Auth: temp tokens (BACK-02)
CREATE TABLE IF NOT EXISTS temp_tokens (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE,
    expires_at TEXT NOT NULL,
    used INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Schema version tracking
CREATE TABLE IF NOT EXISTS schema_version (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


def apply_schema(conn) -> None:
    """Execute the schema SQL and record schema version 1.

    Uses executescript for multi-statement execution. Inserts schema version
    only if not already present (idempotent).
    """
    conn.executescript(SCHEMA_SQL)
    conn.execute(
        "INSERT OR IGNORE INTO schema_version (version) VALUES (?)",
        (1,),
    )
    conn.commit()
