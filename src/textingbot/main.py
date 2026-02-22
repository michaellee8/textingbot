"""FastAPI application entry point with lifespan-managed database connection."""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from textingbot.config import settings
from textingbot.db.connection import close_db, init_db
from textingbot.memory.git_ops import init_memory_repo


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application lifecycle: DB init on startup, close on shutdown."""
    os.makedirs("data", exist_ok=True)
    app.state.db = init_db(settings.database_path)
    # Initialize memory git repository (idempotent)
    init_memory_repo(settings.memory_root)
    yield
    close_db(app.state.db)


app = FastAPI(title="TextingBot API", version="0.1.0", lifespan=lifespan)

# Import and include routers after app creation to avoid circular imports
from textingbot.api.v1.router import v1_router  # noqa: E402

app.include_router(v1_router, prefix="/api/v1")
