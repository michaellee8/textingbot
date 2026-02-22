"""Fixed INSERT queries and read query helpers (MEMO-09).

Agent write operations use ONLY the fixed parameterized INSERT statements
defined in FIXED_INSERTS. No dynamic INSERT/UPDATE/DELETE is allowed through
this module (except mark_temp_token_used which is a controlled single UPDATE).

Read operations use the read_query helper for dynamic SELECT queries.
"""

from typing import Any

import libsql

# Fixed parameterized INSERT statements -- agent tools call these through
# the wrapper functions below. The SQL cannot be modified at runtime.
FIXED_INSERTS: dict[str, str] = {
    "add_person": """
        INSERT INTO persons (slug, display_name)
        VALUES (?, ?)
    """,
    "add_name_mapping": """
        INSERT INTO person_name_mappings (person_slug, app_name, username, display_name, is_current)
        VALUES (?, ?, ?, ?, ?)
    """,
    "add_contact_management": """
        INSERT INTO contact_management (person_slug, status)
        VALUES (?, ?)
    """,
    "add_message": """
        INSERT INTO messages (person_slug, app_name, content, direction, timestamp, source_agent)
        VALUES (?, ?, ?, ?, ?, ?)
    """,
    "add_post": """
        INSERT INTO posts (person_slug, app_name, content, media_refs, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """,
    "add_media_ref": """
        INSERT INTO media_refs (person_slug, filename, source_type, source_id)
        VALUES (?, ?, ?, ?)
    """,
    "add_draft": """
        INSERT INTO drafts (person_slug, content, tone)
        VALUES (?, ?, ?)
    """,
    "update_agent_state": """
        INSERT OR REPLACE INTO agent_state (agent_type, last_active_at, metadata)
        VALUES (?, datetime('now'), ?)
    """,
    "add_temp_token": """
        INSERT INTO temp_tokens (token, expires_at)
        VALUES (?, ?)
    """,
}


# --- Wrapper functions for fixed inserts ---


def insert_person(
    conn: libsql.Connection, slug: str, display_name: str | None = None
) -> None:
    """Insert a new person with the given slug."""
    conn.execute(FIXED_INSERTS["add_person"], (slug, display_name))
    conn.commit()


def insert_name_mapping(
    conn: libsql.Connection,
    person_slug: str,
    app_name: str,
    username: str,
    display_name: str | None = None,
    is_current: int = 1,
) -> None:
    """Insert a name mapping linking a username to a person slug."""
    conn.execute(
        FIXED_INSERTS["add_name_mapping"],
        (person_slug, app_name, username, display_name, is_current),
    )
    conn.commit()


def insert_contact_management(
    conn: libsql.Connection, person_slug: str, status: str = "pending"
) -> None:
    """Insert a contact management entry for a person."""
    conn.execute(FIXED_INSERTS["add_contact_management"], (person_slug, status))
    conn.commit()


def insert_message(
    conn: libsql.Connection,
    person_slug: str,
    app_name: str,
    content: str,
    direction: str,
    timestamp: str,
    source_agent: str | None = None,
) -> None:
    """Insert a message associated with a person slug."""
    conn.execute(
        FIXED_INSERTS["add_message"],
        (person_slug, app_name, content, direction, timestamp, source_agent),
    )
    conn.commit()


def insert_post(
    conn: libsql.Connection,
    person_slug: str,
    app_name: str,
    content: str | None,
    media_refs: str | None,
    timestamp: str,
) -> None:
    """Insert a social media post associated with a person slug."""
    conn.execute(
        FIXED_INSERTS["add_post"],
        (person_slug, app_name, content, media_refs, timestamp),
    )
    conn.commit()


def insert_media_ref(
    conn: libsql.Connection,
    person_slug: str,
    filename: str,
    source_type: str,
    source_id: int | None = None,
) -> None:
    """Insert a media reference for a person."""
    conn.execute(
        FIXED_INSERTS["add_media_ref"],
        (person_slug, filename, source_type, source_id),
    )
    conn.commit()


def insert_draft(
    conn: libsql.Connection,
    person_slug: str,
    content: str,
    tone: str | None = None,
) -> None:
    """Insert a draft response for a person."""
    conn.execute(FIXED_INSERTS["add_draft"], (person_slug, content, tone))
    conn.commit()


def update_agent_state(
    conn: libsql.Connection,
    agent_type: str,
    metadata: str | None = None,
) -> None:
    """Update (or insert) agent state with current timestamp."""
    conn.execute(FIXED_INSERTS["update_agent_state"], (agent_type, metadata))
    conn.commit()


def insert_temp_token(
    conn: libsql.Connection, token: str, expires_at: str
) -> None:
    """Insert a single-use temp token with expiry."""
    conn.execute(FIXED_INSERTS["add_temp_token"], (token, expires_at))
    conn.commit()


# --- Read query helper ---


def read_query(
    conn: libsql.Connection, sql: str, params: tuple[Any, ...] = ()
) -> list[Any]:
    """Execute a dynamic SELECT query and return all results.

    This is the only path for dynamic queries. It is restricted to SELECT
    statements by convention (enforced by code review, not runtime checks).

    Args:
        conn: Database connection.
        sql: SQL SELECT query string.
        params: Query parameters.

    Returns:
        List of result rows from fetchall().
    """
    cursor = conn.execute(sql, params)
    return cursor.fetchall()


# --- Controlled single UPDATE ---


def mark_temp_token_used(conn: libsql.Connection, token_id: int) -> None:
    """Mark a temp token as used (single-use exchange)."""
    conn.execute("UPDATE temp_tokens SET used = 1 WHERE id = ?", (token_id,))
    conn.commit()
