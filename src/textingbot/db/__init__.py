"""Database module for textingbot.

Re-exports key functions for convenient imports:
    from textingbot.db import init_db, close_db, read_query, insert_message, ...
"""

from textingbot.db.connection import close_db, init_db
from textingbot.db.queries import (
    insert_contact_management,
    insert_draft,
    insert_media_ref,
    insert_message,
    insert_name_mapping,
    insert_person,
    insert_post,
    insert_temp_token,
    mark_temp_token_used,
    read_query,
    update_agent_state,
)

__all__ = [
    "init_db",
    "close_db",
    "read_query",
    "insert_person",
    "insert_name_mapping",
    "insert_contact_management",
    "insert_message",
    "insert_post",
    "insert_media_ref",
    "insert_draft",
    "update_agent_state",
    "insert_temp_token",
    "mark_temp_token_used",
]
