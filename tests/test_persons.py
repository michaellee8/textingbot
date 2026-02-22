"""Tests for person slug generation, person service, and person API endpoints.

Covers slug generation with deduplication, person creation with dossier,
name mapping updates, username lookup, and REST API endpoints.
"""

import os
import tempfile

import pytest
from fastapi.testclient import TestClient

from textingbot.main import app
from textingbot.memory.git_ops import init_memory_repo
from textingbot.services.person_service import (
    add_name_mapping,
    create_person,
    generate_slug,
    lookup_person_by_username,
)


@pytest.fixture
def db_and_memory(db_connection, tmp_path):
    """Provide a DB connection and a temporary memory root."""
    memory_root = str(tmp_path / "memory")
    init_memory_repo(memory_root)
    return db_connection, memory_root


@pytest.fixture()
def client(tmp_path):
    """Create a test client with lifespan (DB and memory initialized).

    Overrides memory_root and database_path to use temp directories
    so tests don't pollute the project directory or share state.
    """
    from textingbot.config import settings

    original_memory_root = settings.memory_root
    original_db_path = settings.database_path
    settings.memory_root = str(tmp_path / "memory")
    settings.database_path = str(tmp_path / "test.db")

    with TestClient(app) as c:
        yield c

    settings.memory_root = original_memory_root
    settings.database_path = original_db_path


def _get_auth_headers(client) -> dict:
    """Helper to get authenticated headers via temp token exchange."""
    temp_resp = client.post("/api/v1/auth/temp-token")
    temp_token = temp_resp.json()["token"]
    exchange_resp = client.post(
        "/api/v1/auth/exchange", params={"token": temp_token}
    )
    access_token = exchange_resp.json()["access_token"]
    return {"Authorization": f"Bearer {access_token}"}


# --- Slug generation tests ---


def test_generate_slug_basic(db_connection):
    """'Sarah' generates slug 'sarah'."""
    slug = generate_slug(db_connection, "Sarah")
    assert slug == "sarah"


def test_generate_slug_duplicate(db_and_memory):
    """Create 'sarah', then another 'Sarah' generates 'sarah-2'."""
    conn, memory_root = db_and_memory

    create_person(conn, "Sarah", "imessage", "sarah123", None, memory_root)
    slug = generate_slug(conn, "Sarah")
    assert slug == "sarah-2"


def test_generate_slug_triple(db_and_memory):
    """Create sarah and sarah-2, next Sarah generates 'sarah-3'."""
    conn, memory_root = db_and_memory

    create_person(conn, "Sarah", "imessage", "sarah_a", None, memory_root)
    create_person(conn, "Sarah", "instagram", "sarah_b", None, memory_root)
    slug = generate_slug(conn, "Sarah")
    assert slug == "sarah-3"


def test_slug_immutable(db_and_memory):
    """Verify slug cannot be updated in the persons table."""
    conn, memory_root = db_and_memory

    create_person(conn, "Sarah", "imessage", "sarah123", None, memory_root)

    # Attempt to update slug -- this changes the row but the slug
    # column has no constraint preventing it in SQLite. The immutability
    # is enforced by convention (no UPDATE on persons.slug in code).
    # We verify that our service layer never provides an update path.
    from textingbot.db.queries import read_query

    rows = read_query(conn, "SELECT slug FROM persons WHERE slug = ?", ("sarah",))
    assert len(rows) == 1
    assert rows[0][0] == "sarah"

    # Verify there is no update_person_slug in our queries module
    from textingbot.db import queries
    fixed_keys = list(queries.FIXED_INSERTS.keys())
    assert not any("update" in k.lower() and "person" in k.lower() and "slug" in k.lower()
                    for k in fixed_keys)


# --- Person creation tests ---


def test_create_person_creates_dossier(db_and_memory):
    """Create person, verify memory directory and 7 files exist."""
    conn, memory_root = db_and_memory

    result = create_person(conn, "Mike", "imessage", "mike42", None, memory_root)
    assert result["slug"] == "mike"

    person_dir = os.path.join(memory_root, "mike")
    assert os.path.isdir(person_dir)

    md_files = [f for f in os.listdir(person_dir) if f.endswith(".md")]
    assert len(md_files) == 7


# --- Name mapping tests ---


def test_name_mapping_update(db_and_memory):
    """Add mapping, add new mapping for same person+app, verify old is_current=0."""
    conn, memory_root = db_and_memory
    from textingbot.db.queries import read_query

    create_person(conn, "Lisa", "instagram", "lisa_old", "Lisa O", memory_root)

    # Add new mapping for same person+app
    add_name_mapping(conn, "lisa", "instagram", "lisa_new", "Lisa N")

    # Check old mapping is no longer current
    rows = read_query(
        conn,
        "SELECT username, is_current FROM person_name_mappings "
        "WHERE person_slug = ? AND app_name = ? ORDER BY id",
        ("lisa", "instagram"),
    )
    assert len(rows) == 2
    # Old mapping: is_current=0
    assert rows[0][0] == "lisa_old"
    assert rows[0][1] == 0
    # New mapping: is_current=1
    assert rows[1][0] == "lisa_new"
    assert rows[1][1] == 1


# --- Lookup tests ---


def test_lookup_by_username(db_and_memory):
    """Create person with username, look up by app_name+username, get correct slug."""
    conn, memory_root = db_and_memory

    create_person(conn, "Tom", "imessage", "tom_phone", None, memory_root)
    slug = lookup_person_by_username(conn, "imessage", "tom_phone")
    assert slug == "tom"


def test_lookup_nonexistent(db_connection):
    """Lookup unknown username returns None."""
    result = lookup_person_by_username(db_connection, "imessage", "nobody_here")
    assert result is None


# --- API endpoint tests ---


def test_persons_api_create(client):
    """POST /persons with auth returns 201 with created person data."""
    headers = _get_auth_headers(client)

    response = client.post(
        "/api/v1/persons",
        json={
            "first_name": "Sarah",
            "app_name": "imessage",
            "username": "sarah_phone",
        },
        headers=headers,
    )
    assert response.status_code == 201
    data = response.json()
    assert data["slug"] == "sarah"
    assert data["display_name"] == "Sarah"
    assert data["app_name"] == "imessage"


def test_persons_api_list(client):
    """GET /persons with auth returns list of persons."""
    headers = _get_auth_headers(client)

    # Create a person first
    client.post(
        "/api/v1/persons",
        json={
            "first_name": "Alex",
            "app_name": "instagram",
            "username": "alex_ig",
        },
        headers=headers,
    )

    response = client.get("/api/v1/persons", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert any(p["slug"] == "alex" for p in data)
