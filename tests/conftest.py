import os
import tempfile

import pytest


@pytest.fixture
def db_connection():
    """Create a temporary database, initialize it, and yield the connection.

    Cleans up the temp file after the test completes.
    """
    from textingbot.db.connection import init_db, close_db

    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp_path = tmp.name
    tmp.close()

    conn = init_db(tmp_path)
    yield conn

    close_db(conn)
    # Clean up temp database files (main + WAL/SHM)
    for suffix in ("", "-wal", "-shm"):
        path = tmp_path + suffix
        if os.path.exists(path):
            os.unlink(path)
