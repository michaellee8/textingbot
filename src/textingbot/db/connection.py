"""libSQL database connection management.

Provides init_db and close_db for managing the database lifecycle.
Uses synchronous sqlite3-compatible API (local-only, fast operations).
"""

import os

import libsql

from textingbot.db.schema import apply_schema


def init_db(db_path: str) -> libsql.Connection:
    """Initialize libSQL database with WAL mode and schema.

    Args:
        db_path: Path to the database file. Parent directory is created
                 if it does not exist.

    Returns:
        An initialized libsql.Connection with schema applied.
    """
    # Ensure parent directory exists
    parent = os.path.dirname(db_path)
    if parent:
        os.makedirs(parent, exist_ok=True)

    conn = libsql.connect(db_path)

    # Enable WAL mode for concurrent read/write
    conn.execute("PRAGMA journal_mode=WAL")

    # Apply schema (idempotent)
    apply_schema(conn)

    return conn


def close_db(conn: libsql.Connection) -> None:
    """Close the database connection."""
    conn.close()
