"""Person service: slug generation, person creation, name mapping, and lookup.

Handles the person identity lifecycle including immutable slug assignment,
cross-app name mapping with change logging, and dossier directory creation.
"""

import re

from textingbot.db.queries import (
    insert_contact_management,
    insert_name_mapping,
    insert_person,
    read_query,
)
from textingbot.memory.filesystem import create_person_dossier


def generate_slug(conn, first_name: str) -> str:
    """Generate a unique slug from a first name.

    Slug format: lowercase first name, non-alphanumeric chars stripped
    (hyphens kept). Duplicates get incrementing suffix: sarah, sarah-2, sarah-3.

    Args:
        conn: Database connection.
        first_name: The person's first name.

    Returns:
        A unique slug string.
    """
    # Lowercase and strip non-alphanumeric chars (keep hyphens)
    base = re.sub(r"[^a-z0-9-]", "", first_name.lower())
    if not base:
        base = "unknown"

    # Query existing slugs that start with this base name
    rows = read_query(
        conn,
        "SELECT slug FROM persons WHERE slug = ? OR slug LIKE ?",
        (base, f"{base}-%"),
    )

    if not rows:
        return base

    existing_slugs = {row[0] for row in rows}

    if base not in existing_slugs:
        return base

    # Find the highest suffix number
    max_suffix = 1
    for slug in existing_slugs:
        if slug == base:
            continue
        # Extract suffix number from "base-N" pattern
        suffix_part = slug[len(base) + 1 :]  # skip "base-"
        if suffix_part.isdigit():
            max_suffix = max(max_suffix, int(suffix_part))

    return f"{base}-{max_suffix + 1}"


def create_person(
    conn,
    first_name: str,
    app_name: str,
    username: str,
    display_name: str | None,
    memory_root: str,
) -> dict:
    """Create a new person with DB entries, name mapping, and dossier.

    Generates a unique slug, inserts into persons, person_name_mappings,
    and contact_management tables, then creates the filesystem dossier.

    Args:
        conn: Database connection.
        first_name: The person's first name (used for slug generation).
        app_name: The messaging app name (e.g., "imessage", "instagram").
        username: The person's username on the app.
        display_name: Optional display name override.
        memory_root: Path to the memory repository root.

    Returns:
        Dict with slug, display_name, and app_name.
    """
    slug = generate_slug(conn, first_name)

    # Insert into persons table
    insert_person(conn, slug, display_name or first_name)

    # Insert into person_name_mappings
    insert_name_mapping(conn, slug, app_name, username, display_name, is_current=1)

    # Insert into contact_management with pending status
    insert_contact_management(conn, slug, status="pending")

    # Create dossier directory with markdown files
    create_person_dossier(memory_root, slug)

    return {
        "slug": slug,
        "display_name": display_name or first_name,
        "app_name": app_name,
    }


def add_name_mapping(
    conn,
    person_slug: str,
    app_name: str,
    username: str,
    display_name: str | None,
) -> None:
    """Add a name mapping for a person, marking previous mapping as not current.

    This is the ONE allowed non-fixed update -- name change logging.
    The old mapping for the same person+app is marked is_current=0,
    and a new mapping with is_current=1 is inserted.

    Args:
        conn: Database connection.
        person_slug: The person's slug.
        app_name: The messaging app name.
        username: The new username.
        display_name: Optional display name.
    """
    # Mark existing mapping for this person+app as not current
    conn.execute(
        "UPDATE person_name_mappings SET is_current = 0 "
        "WHERE person_slug = ? AND app_name = ? AND is_current = 1",
        (person_slug, app_name),
    )
    conn.commit()

    # Insert new mapping as current
    insert_name_mapping(conn, person_slug, app_name, username, display_name, is_current=1)


def lookup_person_by_username(conn, app_name: str, username: str) -> str | None:
    """Look up a person slug by app name and username.

    Args:
        conn: Database connection.
        app_name: The messaging app name.
        username: The username to look up.

    Returns:
        The person_slug if found, None otherwise.
    """
    rows = read_query(
        conn,
        "SELECT person_slug FROM person_name_mappings "
        "WHERE app_name = ? AND username = ? AND is_current = 1",
        (app_name, username),
    )

    if rows:
        return rows[0][0]
    return None
