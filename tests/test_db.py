"""Tests for the database layer: schema, connection, fixed queries, and read_query."""

import pytest

from textingbot.db.queries import (
    insert_message,
    insert_name_mapping,
    insert_person,
    read_query,
)


# -- Table names expected in the schema --
EXPECTED_TABLES = [
    "persons",
    "person_name_mappings",
    "contact_management",
    "messages",
    "posts",
    "media_refs",
    "drafts",
    "agent_state",
    "temp_tokens",
    "schema_version",
]


def test_schema_creates_all_tables(db_connection):
    """Verify all 10 required tables exist after init_db."""
    rows = read_query(
        db_connection,
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name",
    )
    table_names = [row[0] for row in rows]

    for expected in EXPECTED_TABLES:
        assert expected in table_names, f"Missing table: {expected}"


def test_insert_person_and_lookup(db_connection):
    """Insert a person via fixed query, read back via read_query."""
    insert_person(db_connection, slug="sarah", display_name="Sarah")

    rows = read_query(
        db_connection,
        "SELECT slug, display_name FROM persons WHERE slug = ?",
        ("sarah",),
    )
    assert len(rows) == 1
    assert rows[0][0] == "sarah"
    assert rows[0][1] == "Sarah"


def test_insert_message_with_person_slug(db_connection):
    """Insert a person then a message, verify slug association."""
    insert_person(db_connection, slug="mike", display_name="Mike")
    insert_message(
        db_connection,
        person_slug="mike",
        app_name="whatsapp",
        content="Hey, what's up?",
        direction="incoming",
        timestamp="2026-02-22T10:00:00Z",
        source_agent=None,
    )

    rows = read_query(
        db_connection,
        "SELECT person_slug, app_name, content, direction FROM messages WHERE person_slug = ?",
        ("mike",),
    )
    assert len(rows) == 1
    assert rows[0][0] == "mike"
    assert rows[0][1] == "whatsapp"
    assert rows[0][2] == "Hey, what's up?"
    assert rows[0][3] == "incoming"


def test_duplicate_slug_rejected(db_connection):
    """Insert two persons with the same slug; verify UNIQUE constraint raises error."""
    insert_person(db_connection, slug="sarah", display_name="Sarah A")

    with pytest.raises(Exception):
        insert_person(db_connection, slug="sarah", display_name="Sarah B")


def test_name_mapping_lookup(db_connection):
    """Insert person + name mapping, query by app_name + username."""
    insert_person(db_connection, slug="sarah", display_name="Sarah")
    insert_name_mapping(
        db_connection,
        person_slug="sarah",
        app_name="tinder",
        username="sarah123",
        display_name="Sarah S",
        is_current=1,
    )

    rows = read_query(
        db_connection,
        "SELECT person_slug, display_name FROM person_name_mappings WHERE app_name = ? AND username = ?",
        ("tinder", "sarah123"),
    )
    assert len(rows) == 1
    assert rows[0][0] == "sarah"
    assert rows[0][1] == "Sarah S"


def test_read_query_returns_results(db_connection):
    """Verify read_query returns fetchall results (list of tuples)."""
    insert_person(db_connection, slug="test-user", display_name="Test")

    rows = read_query(db_connection, "SELECT slug FROM persons")
    assert isinstance(rows, list)
    assert len(rows) >= 1
    # Each row should be a tuple-like object
    assert rows[0][0] == "test-user"


def test_wal_mode_enabled(db_connection):
    """Verify PRAGMA journal_mode returns 'wal'."""
    rows = read_query(db_connection, "PRAGMA journal_mode")
    journal_mode = rows[0][0]
    assert journal_mode == "wal", f"Expected 'wal', got '{journal_mode}'"
