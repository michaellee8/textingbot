# Phase 1: Foundation - Research

**Researched:** 2026-02-22
**Domain:** Python backend foundation (FastAPI, libSQL, JWT auth, markdown filesystem, OpenAI prompt caching)
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **Person identity system:** Slug format is first name seen, lowercased (e.g., "sarah", "mike"). Duplicates get incrementing suffix ("sarah-2", "sarah-3"). Slug is immutable, never renamed. Cross-app identity auto-suggested by bot, user confirms. Name changes update mapping silently, logged in dossier. Contact allowlist/denylist table in schema
- **Memory file bootstrapping:** 7 files created with section headers only, no template content. Loose separation between files. specific_communication_style.md includes real message snippets. Single git repo for all person directories + me/. One commit per agent update batch. me/ populated by initial device scan. Media directory has no hard limits, agent cannot delete media
- **Auth token lifecycle:** Temp token URL has 5-minute expiry, single-use. Session has no expiry (localhost-only). JWT stored in IndexedDB/localStorage. Unauthenticated access checks local storage first, shows instruction page if no token
- **Prompt caching architecture:** Stable prefix = system instructions + me/ dossier + per-person dossier. Local thread persistence (not on OpenAI servers). Incremental updates (only new messages since last timestamp). Cache invalidation only on user manual dossier edit. Phase 1 deliverable = architecture design doc + validation test confirming cached_tokens > 0

### Claude's Discretion
- Database schema details (table structures, indexes, column types)
- FastAPI project structure and middleware stack
- Git repo initialization and hook configuration
- JWT implementation details (signing algorithm, token structure)
- libSQL connection pooling and configuration

### Deferred Ideas (OUT OF SCOPE)
- Initial device scan implementation (requires Phase 2 + Phase 3)
- Contact allowlist UI (Phase 7 settings UI; Phase 1 only creates schema table)
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| MEMO-01 | libSQL vector-enabled database stores all messages and posts with person slug association | libSQL with F32_BLOB vector columns, vector_top_k for search; schema design patterns in Architecture section |
| MEMO-04 | Per-person markdown dossier directory with fixed slug and 7 files | GitPython for repo management; filesystem patterns in Architecture section |
| MEMO-05 | User's own memory directory (me/) with 3 files | Same filesystem pattern as MEMO-04; me/ excluded from specific_communication_style.md |
| MEMO-06 | Media stored in {person_slug}/medias/ with date-time-description naming; append-only | Filesystem pattern; directory creation with proper naming convention |
| MEMO-07 | Username/display name to person slug mapping maintained in database; slug immutable | Schema design with mapping table; unique constraints and indexes |
| MEMO-08 | Markdown memory directory is a git repo; agent has limited git tools | GitPython for init/add/commit; restricted tool surface |
| MEMO-09 | Agent DB writes use fixed INSERT queries (append-only); reads use dynamic queries in read transactions | libSQL transaction patterns; parameterized query design |
| BACK-01 | FastAPI server exposing REST + WebSocket endpoints | FastAPI with lifespan events; project structure patterns |
| BACK-02 | JWT auth: system tray generates single-use temp token URL, browser exchanges for refresh + auth JWT | PyJWT with HS256; temp token table; token exchange endpoint |
| BACK-05 | SQLite/libSQL database with schema for messages, posts, media refs, person slugs, username mappings, agent timestamps | Complete schema design with all required tables; libSQL connection patterns |
| TEXT-09 | Prompt caching architecture: stable prompt prefix with dynamic suffix | OpenAI Responses API with prompt_cache_key; validation test pattern |
</phase_requirements>

## Summary

Phase 1 builds the data layer, API skeleton, authentication system, markdown memory filesystem, and prompt caching architecture that every subsequent phase depends on. The technology stack is straightforward Python: FastAPI for the web server, libSQL (the `libsql` package v0.1.11) for the database with sqlite3-compatible API and native vector support, PyJWT for JWT token handling, and GitPython for managing the markdown memory git repository.

The most critical design decisions are: (1) the libSQL schema must accommodate messages, posts, media references, person slugs, username mappings, contact management, agent timestamps, and temp auth tokens from day one; (2) the prompt caching architecture must be designed around OpenAI's Responses API where stable prefixes (system instructions + dossiers) precede dynamic content (recent messages) to maximize cache hits; and (3) the JWT auth flow uses a temp-token-exchange pattern where the desktop app generates a single-use URL that the browser exchanges for long-lived access + refresh tokens.

The libSQL `libsql` package provides a sqlite3-compatible synchronous API (`conn.execute`, `conn.commit`, `fetchall`) which is ideal for this project since the database is local-only and SQLite operations are inherently fast. Vector search support via F32_BLOB and vector_top_k is built into libSQL natively, though full vector/FTS5 implementation is deferred to Phase 6.

**Primary recommendation:** Use `libsql` 0.1.11 with sqlite3-compatible API for the database, FastAPI 0.115+ with lifespan events for the server, PyJWT 2.10+ with HS256 for auth, and GitPython 3.1.46 for memory repo management.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| FastAPI | 0.115+ | HTTP server with REST + WebSocket | Official FastAPI docs recommend it; async-native, auto-generated OpenAPI docs, dependency injection |
| libsql | 0.1.11 | Local SQLite/libSQL database with vector support | sqlite3-compatible API; native F32_BLOB vector columns and vector_top_k; recommended by Turso for new projects |
| PyJWT | 2.10+ | JWT token creation and verification | FastAPI official docs recommend PyJWT; lightweight, actively maintained |
| GitPython | 3.1.46 | Programmatic git operations for memory repo | Stable, maintenance mode but actively patched; cleaner API than subprocess for init/add/commit |
| uvicorn | 0.34+ | ASGI server for FastAPI | Standard ASGI server; works with FastAPI out of the box |
| pydantic | 2.10+ | Data validation and settings | Bundled with FastAPI; BaseSettings for configuration management |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pwdlib[argon2] | latest | Password hashing (if needed for future) | FastAPI official docs now recommend pwdlib over passlib; timing-attack-safe |
| python-multipart | latest | Form data parsing for auth endpoints | Required by FastAPI for OAuth2PasswordRequestForm |
| openai | latest | OpenAI API SDK for prompt caching validation | Responses API client for TEXT-09 validation test |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| libsql | sqlite3 (stdlib) | sqlite3 lacks native vector support (F32_BLOB, vector_top_k); libsql is a superset |
| PyJWT | python-jose | python-jose is heavier, less maintained; PyJWT is what FastAPI official docs now use |
| GitPython | subprocess git | subprocess requires parsing CLI output; GitPython provides Python objects for repos/commits |
| libsql (sync) | libsql-client (async) | libsql-client uses different API; libsql has sqlite3-compatible API; SQLite is inherently fast locally so async adds complexity without benefit |

**Installation:**
```bash
pip install fastapi uvicorn[standard] libsql pyjwt gitpython pydantic-settings python-multipart openai
```

## Architecture Patterns

### Recommended Project Structure
```
src/
  textingbot/
    __init__.py
    main.py                  # FastAPI app with lifespan
    config.py                # Pydantic BaseSettings configuration
    api/
      __init__.py
      deps.py                # Shared dependencies (get_db, get_current_user)
      v1/
        __init__.py
        router.py            # Main v1 router aggregating sub-routers
        auth.py              # Auth endpoints (temp token exchange, refresh)
        health.py            # Health check endpoint
        persons.py           # Person slug CRUD endpoints
        messages.py          # Message query endpoints
    db/
      __init__.py
      connection.py          # libSQL connection singleton via lifespan
      schema.py              # CREATE TABLE statements and migrations
      queries.py             # Fixed INSERT queries (append-only) + read query helpers
    memory/
      __init__.py
      filesystem.py          # Create person dirs, 7-file structure, me/ dir
      git_ops.py             # GitPython init, add, commit (restricted operations)
    models/
      __init__.py
      auth.py                # Token models (Pydantic)
      person.py              # Person, PersonSlug models
      message.py             # Message, Post models
    services/
      __init__.py
      auth_service.py        # JWT creation, verification, temp token logic
      person_service.py      # Slug generation, deduplication, mapping
      memory_service.py      # Dossier creation, file management
memory/                      # Git-tracked memory root (outside src/)
  .gitignore                 # Ignore medias/ directories
tests/
  conftest.py
  test_db.py
  test_auth.py
  test_memory.py
  test_prompt_caching.py
```

### Pattern 1: FastAPI Lifespan for Resource Management
**What:** Use the async context manager lifespan pattern to initialize and clean up the database connection
**When to use:** Always -- this is the modern FastAPI pattern replacing deprecated on_event

```python
# Source: https://fastapi.tiangolo.com/advanced/events/
from contextlib import asynccontextmanager
from fastapi import FastAPI
from textingbot.db.connection import init_db, close_db

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize database, run migrations
    db = init_db()
    app.state.db = db
    yield
    # Shutdown: close database connection
    close_db(db)

app = FastAPI(lifespan=lifespan)
```

### Pattern 2: Dependency Injection for DB and Auth
**What:** Use FastAPI's Depends() to inject database connections and authenticated user into route handlers
**When to use:** Every protected endpoint

```python
# Source: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")

def get_db():
    """Get database connection from app state."""
    from textingbot.main import app
    return app.state.db

async def get_current_user(token: str = Depends(oauth2_scheme)):
    """Decode JWT and return current user or raise 401."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except jwt.InvalidTokenError:
        raise credentials_exception
    return user_id
```

### Pattern 3: libSQL Connection with sqlite3-compatible API
**What:** Use the `libsql` package with its sqlite3-compatible interface for local database operations
**When to use:** All database operations

```python
# Source: https://docs.turso.tech/sdk/python/quickstart
import libsql

def init_db(db_path: str = "data/textingbot.db") -> libsql.Connection:
    """Initialize libSQL database with schema."""
    conn = libsql.connect(db_path)
    # Run schema creation
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn
```

### Pattern 4: Append-Only Writes with Read Transactions (MEMO-09)
**What:** Fixed INSERT queries for writes; dynamic SELECT queries wrapped in read transactions
**When to use:** All agent-facing database operations

```python
# Fixed INSERT queries -- agent tools call these directly
FIXED_INSERTS = {
    "add_message": """
        INSERT INTO messages (person_slug, app_name, content, direction, timestamp, source_agent)
        VALUES (?, ?, ?, ?, ?, ?)
    """,
    "add_post": """
        INSERT INTO posts (person_slug, app_name, content, media_refs, timestamp)
        VALUES (?, ?, ?, ?, ?)
    """,
}

def insert_message(conn, person_slug, app_name, content, direction, timestamp, source_agent):
    """Fixed insert -- agent cannot modify this query."""
    conn.execute(FIXED_INSERTS["add_message"],
                 (person_slug, app_name, content, direction, timestamp, source_agent))
    conn.commit()

def read_query(conn, sql: str, params: tuple = ()):
    """Execute a dynamic read query inside a read transaction."""
    # libSQL/SQLite: BEGIN TRANSACTION is read-only if only SELECTs are issued
    # For explicit read-only, use BEGIN DEFERRED which is the default
    cursor = conn.execute(sql, params)
    return cursor.fetchall()
```

### Pattern 5: Temp Token Exchange Auth Flow (BACK-02)
**What:** System tray generates a single-use temp token with 5-min expiry; browser exchanges it for JWT access + refresh tokens
**When to use:** Initial authentication flow

```python
import secrets
import jwt
from datetime import datetime, timedelta, timezone

def create_temp_token(conn) -> str:
    """Generate a single-use temp token stored in DB with 5-min expiry."""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=5)
    conn.execute(
        "INSERT INTO temp_tokens (token, expires_at, used) VALUES (?, ?, 0)",
        (token, expires_at.isoformat())
    )
    conn.commit()
    return token

def exchange_temp_token(conn, temp_token: str) -> dict:
    """Exchange temp token for access + refresh JWT. Single-use: first caller wins."""
    row = conn.execute(
        "SELECT id, expires_at, used FROM temp_tokens WHERE token = ?",
        (temp_token,)
    ).fetchone()
    if not row or row[2] == 1:  # not found or already used
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    if datetime.fromisoformat(row[1]) < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Token expired")
    # Mark as used (single-use)
    conn.execute("UPDATE temp_tokens SET used = 1 WHERE id = ?", (row[0],))
    conn.commit()
    # Generate JWT pair
    access_token = create_jwt(subject="user", expires_delta=None)  # no expiry per user decision
    refresh_token = create_jwt(subject="user", token_type="refresh", expires_delta=None)
    return {"access_token": access_token, "refresh_token": refresh_token, "token_type": "bearer"}

def create_jwt(subject: str, token_type: str = "access", expires_delta: timedelta | None = None) -> str:
    """Create a JWT with HS256 signing."""
    payload = {"sub": subject, "type": token_type, "iat": datetime.now(timezone.utc)}
    if expires_delta:
        payload["exp"] = datetime.now(timezone.utc) + expires_delta
    # Note: no exp for session tokens per user decision (localhost-only, no expiry)
    return jwt.encode(payload, SECRET_KEY, algorithm="HS256")
```

### Pattern 6: Memory Filesystem with Git (MEMO-04, MEMO-05, MEMO-08)
**What:** Create per-person markdown directories with 7 files, tracked by a single git repo
**When to use:** When a new person is first encountered

```python
import os
from git import Repo

PERSON_DOSSIER_FILES = [
    "important_facts.md",
    "short_term_facts.md",
    "important_dates.md",
    "personality.md",
    "preferences.md",
    "communication_style.md",
    "specific_communication_style.md",
]

ME_DOSSIER_FILES = [
    "communication_style.md",
    "personality.md",
    "preferences.md",
]

DOSSIER_HEADERS = {
    "important_facts.md": "# Important Facts\n",
    "short_term_facts.md": "# Short-Term Facts\n",
    "important_dates.md": "# Important Dates\n",
    "personality.md": "# Personality\n",
    "preferences.md": "# Preferences\n",
    "communication_style.md": "# Communication Style\n",
    "specific_communication_style.md": "# Specific Communication Style\n",
}

def init_memory_repo(memory_root: str) -> Repo:
    """Initialize the memory directory as a git repo if not already."""
    if not os.path.exists(os.path.join(memory_root, ".git")):
        repo = Repo.init(memory_root)
        # Create .gitignore for medias/
        gitignore_path = os.path.join(memory_root, ".gitignore")
        with open(gitignore_path, "w") as f:
            f.write("**/medias/\n")
        repo.index.add([".gitignore"])
        repo.index.commit("init: memory repository")
        return repo
    return Repo(memory_root)

def create_person_dossier(memory_root: str, slug: str, is_me: bool = False):
    """Create a person's dossier directory with header-only files."""
    person_dir = os.path.join(memory_root, slug)
    os.makedirs(person_dir, exist_ok=True)
    os.makedirs(os.path.join(person_dir, "medias"), exist_ok=True)

    files = ME_DOSSIER_FILES if is_me else PERSON_DOSSIER_FILES
    for filename in files:
        filepath = os.path.join(person_dir, filename)
        if not os.path.exists(filepath):
            with open(filepath, "w") as f:
                f.write(DOSSIER_HEADERS[filename])

    # Stage and commit
    repo = Repo(memory_root)
    repo.index.add([os.path.join(slug, f) for f in files])
    repo.index.commit(f"init: create dossier for {slug}")
```

### Anti-Patterns to Avoid
- **Using async libSQL when running locally:** SQLite operations on local disk are fast (microseconds). Using async wrappers adds complexity (thread pool executors) without measurable benefit. Use synchronous libsql.connect()
- **Storing JWT secrets in code:** Use Pydantic BaseSettings to load SECRET_KEY from environment variable or .env file
- **Creating separate git repos per person:** Use a single repo for all memory directories as specified in user decisions
- **Allowing dynamic INSERT queries:** Agent write operations MUST use fixed parameterized INSERT statements. Only SELECT queries can be dynamic (in read transactions)
- **Using python-jose instead of PyJWT:** python-jose is less maintained; FastAPI official docs now recommend PyJWT
- **Using @app.on_event("startup"):** Deprecated; use lifespan async context manager instead

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| JWT creation/verification | Custom token encoding | PyJWT `jwt.encode()`/`jwt.decode()` | Signature verification, expiry handling, algorithm validation are easy to get wrong |
| Git operations | subprocess calls to git CLI | GitPython `Repo`, `repo.index.add()`, `repo.index.commit()` | Object-oriented API, error handling, no CLI output parsing |
| Password hashing | hashlib/bcrypt direct | pwdlib with argon2 | Timing attack prevention, algorithm upgrades, salt management |
| API documentation | Manual OpenAPI spec | FastAPI auto-generation | FastAPI generates OpenAPI 3.1 from route decorators and Pydantic models |
| Request validation | Manual type checking | Pydantic models in route params | Automatic validation, serialization, error messages |
| Secret key generation | Manual random strings | `openssl rand -hex 32` or `secrets.token_hex(32)` | Cryptographically secure randomness |
| Database migrations | Manual ALTER TABLE tracking | Schema versioning table with version checks | Tracks applied migrations, prevents double-apply |

**Key insight:** This phase is all infrastructure -- every component has well-established library solutions. Hand-rolling any of these introduces subtle bugs (JWT timing attacks, git corruption, SQL injection) that are already solved by the recommended libraries.

## Common Pitfalls

### Pitfall 1: libSQL Connection Not Thread-Safe
**What goes wrong:** Sharing a single libSQL connection across multiple async request handlers causes "database is locked" errors or data corruption
**Why it happens:** SQLite/libSQL connections are not thread-safe by default; FastAPI handles requests concurrently
**How to avoid:** Create connection with WAL mode enabled (`PRAGMA journal_mode=WAL`); for Phase 1 with synchronous operations, this is sufficient since FastAPI runs sync handlers in a thread pool. If needed later, use a connection-per-request pattern
**Warning signs:** Intermittent "database is locked" errors under concurrent requests

### Pitfall 2: JWT Without Expiry Creates Revocation Problem
**What goes wrong:** User decision says "no expiry" for sessions (localhost-only). But if a token is compromised, there is no way to invalidate it
**Why it happens:** JWTs are stateless -- without expiry, they are valid forever
**How to avoid:** Accept the tradeoff (it is localhost-only, so the attack surface is minimal). Implement a simple token version/generation counter in the DB that gets checked on each request. If the user wants to invalidate all sessions, increment the counter
**Warning signs:** N/A -- this is by design for localhost-only operation

### Pitfall 3: Forgetting conn.commit() After Writes
**What goes wrong:** Data inserted but not visible to subsequent queries; appears to be lost
**Why it happens:** libSQL (like sqlite3) requires explicit commit for write operations
**How to avoid:** Always call conn.commit() after INSERT/UPDATE/DELETE operations. Consider a context manager wrapper that auto-commits
**Warning signs:** Inserts succeed without error but data is missing on read

### Pitfall 4: Person Slug Collision Not Handled
**What goes wrong:** Two people named "Sarah" both get slug "sarah", causing data cross-contamination
**Why it happens:** Slug generation doesn't check for existing slugs
**How to avoid:** Always query existing slugs before creating a new one. Implement the incrementing suffix logic: "sarah" -> "sarah-2" -> "sarah-3". Use a UNIQUE constraint on the slug column
**Warning signs:** Test with duplicate names fails

### Pitfall 5: Prompt Cache Key Not Consistent
**What goes wrong:** OpenAI prompt caching shows cached_tokens = 0 on every request despite identical prefixes
**Why it happens:** Even minor differences in the prompt prefix (whitespace, ordering, timestamp) break cache matching. The cache matches prefix tokens exactly, in 128-token blocks, starting from the first token
**How to avoid:** Design the stable prefix to be byte-identical across requests. Use prompt_cache_key parameter for improved routing. Do NOT include timestamps or variable content in the prefix. Place all dynamic content (recent messages, task instructions) at the end
**Warning signs:** cached_tokens stays at 0 in usage.prompt_tokens_details

### Pitfall 6: Git Repo in Memory Directory Gets Corrupted
**What goes wrong:** Concurrent writes to the git repo (from multiple agent calls) cause index.lock conflicts or corrupt objects
**Why it happens:** Git operations are not atomic; concurrent index.add/commit calls interfere
**How to avoid:** Serialize all git operations through a single function with a threading.Lock or asyncio.Lock. Agent commits should be batched (one commit per update batch, not per file)
**Warning signs:** GitPython raises `GitCommandError` about index.lock

### Pitfall 7: SQLite WAL Mode Not Enabled
**What goes wrong:** Concurrent reads block on writes, causing timeout errors
**Why it happens:** SQLite default journal mode (DELETE) uses exclusive locking
**How to avoid:** Enable WAL mode on connection: `conn.execute("PRAGMA journal_mode=WAL")`. WAL allows concurrent reads during writes
**Warning signs:** Read queries timeout when writes are happening

## Code Examples

### Complete Database Schema (BACK-05, MEMO-01, MEMO-07, MEMO-09)

```sql
-- Source: Designed based on requirements MEMO-01, MEMO-07, BACK-05
-- Enable WAL mode for concurrent read/write
PRAGMA journal_mode=WAL;

-- Person identity (MEMO-07)
CREATE TABLE IF NOT EXISTS persons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    slug TEXT NOT NULL UNIQUE,           -- immutable slug, e.g., "sarah", "sarah-2"
    display_name TEXT,                    -- current display name
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Username/display name to slug mapping (MEMO-07)
CREATE TABLE IF NOT EXISTS person_name_mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    app_name TEXT NOT NULL,              -- e.g., "tinder", "whatsapp"
    username TEXT NOT NULL,              -- username in that app
    display_name TEXT,                   -- display name in that app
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
    source_agent TEXT,                   -- 'device_control' or NULL
    embedding F32_BLOB(1536),            -- vector embedding (Phase 6)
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
    media_refs TEXT,                     -- JSON array of media filenames
    timestamp TEXT NOT NULL,
    embedding F32_BLOB(1536),            -- vector embedding (Phase 6)
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Media references (MEMO-06)
CREATE TABLE IF NOT EXISTS media_refs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    filename TEXT NOT NULL,              -- {date}-{time}-{short-description}
    source_type TEXT NOT NULL CHECK(source_type IN ('message', 'post', 'profile')),
    source_id INTEGER,                   -- references messages.id or posts.id
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Draft responses
CREATE TABLE IF NOT EXISTS drafts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    content TEXT NOT NULL,
    tone TEXT,                           -- e.g., "casual", "flirty", "formal"
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending', 'approved', 'edited', 'dismissed', 'sent')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    resolved_at TEXT
);

-- Agent timestamps (TEXT-11)
CREATE TABLE IF NOT EXISTS agent_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_type TEXT NOT NULL UNIQUE CHECK(agent_type IN ('texting', 'device_control')),
    last_active_at TEXT NOT NULL DEFAULT (datetime('now')),
    metadata TEXT                        -- JSON for additional agent state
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
```

### OpenAI Prompt Caching Validation Test (TEXT-09)

```python
# Source: https://developers.openai.com/api/docs/guides/prompt-caching/
from openai import OpenAI

def test_prompt_caching():
    """Validate that prompt caching works with our stable prefix design.

    Success criterion: cached_tokens > 0 on the second invocation.
    Requires: prompt prefix >= 1024 tokens.
    """
    client = OpenAI()

    # Build a stable prefix that exceeds 1024 tokens
    # In production: system instructions + me/ dossier + person dossier
    system_instructions = """You are a texting assistant that matches the user's
    communication style. You maintain memory of conversations and produce
    contextually aware responses..."""  # (expanded to ~500 tokens)

    me_dossier = "# My Communication Style\n..."  # (expanded to ~300 tokens)
    person_dossier = "# Sarah - Important Facts\n..."  # (expanded to ~300 tokens)

    # Stable prefix must be identical across calls
    stable_input = [
        {"role": "developer", "content": system_instructions},
        {"role": "user", "content": f"[USER PROFILE]\n{me_dossier}"},
        {"role": "user", "content": f"[PERSON DOSSIER]\n{person_dossier}"},
    ]

    # First call: primes the cache
    response1 = client.responses.create(
        model="gpt-5-codex",
        instructions=system_instructions,
        input=stable_input + [{"role": "user", "content": "Generate 3 draft replies to: 'Hey, how are you?'"}],
        store=False,  # stateless, local thread persistence
    )
    cached_tokens_1 = response1.usage.prompt_tokens_details.cached_tokens

    # Second call: same prefix, different dynamic suffix
    response2 = client.responses.create(
        model="gpt-5-codex",
        instructions=system_instructions,
        input=stable_input + [{"role": "user", "content": "Generate 3 draft replies to: 'What are you up to tonight?'"}],
        store=False,
    )
    cached_tokens_2 = response2.usage.prompt_tokens_details.cached_tokens

    assert cached_tokens_2 > 0, (
        f"Prompt caching failed: cached_tokens={cached_tokens_2} on second call. "
        f"First call cached_tokens={cached_tokens_1}. "
        f"Ensure stable prefix exceeds 1024 tokens and is byte-identical."
    )
    print(f"Prompt caching validated: {cached_tokens_2} tokens cached on second call")
```

### FastAPI App Initialization

```python
# Source: https://fastapi.tiangolo.com/advanced/events/
from contextlib import asynccontextmanager
from fastapi import FastAPI
from textingbot.config import settings
from textingbot.db.connection import init_db, close_db
from textingbot.db.schema import apply_schema
from textingbot.memory.filesystem import init_memory_repo

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    db = init_db(settings.database_path)
    apply_schema(db)
    app.state.db = db
    app.state.memory_repo = init_memory_repo(settings.memory_root)
    yield
    # Shutdown
    close_db(db)

app = FastAPI(
    title="TextingBot API",
    version="0.1.0",
    lifespan=lifespan,
)

# Include routers
from textingbot.api.v1.router import v1_router
app.include_router(v1_router, prefix="/api/v1")
```

### Configuration with Pydantic BaseSettings

```python
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # Database
    database_path: str = "data/textingbot.db"

    # Memory filesystem
    memory_root: str = "memory"

    # JWT Auth
    secret_key: str = "CHANGE-ME-generate-with-openssl-rand-hex-32"
    jwt_algorithm: str = "HS256"

    # Server
    host: str = "127.0.0.1"
    port: int = 8000

    # OpenAI (for prompt caching validation)
    openai_api_key: str = ""

    model_config = {"env_prefix": "TEXTINGBOT_", "env_file": ".env"}

settings = Settings()
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| python-jose for JWT | PyJWT | 2024-2025; FastAPI docs updated | Lighter dependency, better maintained |
| passlib for password hashing | pwdlib | 2024; FastAPI docs updated | Modern API, argon2 default, timing-attack safe |
| @app.on_event("startup") | lifespan async context manager | FastAPI 0.93+ (2023) | Cleaner resource management, shared state |
| Chat Completions API | Responses API | OpenAI 2025 | Native conversation state, prompt caching, tools |
| Manual prompt caching | Automatic prompt caching | OpenAI 2024 | No code changes needed; 1024+ token prefix auto-cached |
| libsql-experimental / libsql-client | libsql (0.1.x) | Turso Sept 2025 | Unified package, sqlite3-compatible API, deprecated old packages |

**Deprecated/outdated:**
- **python-jose:** Less maintained; FastAPI docs switched to PyJWT
- **passlib:** FastAPI docs switched to pwdlib
- **libsql-client / libsql-experimental:** Deprecated in favor of unified `libsql` package
- **@app.on_event("startup/shutdown"):** Deprecated in favor of lifespan context manager
- **Chat Completions API for new projects:** Responses API is the recommended API going forward

## Open Questions

1. **libSQL async compatibility with FastAPI**
   - What we know: The `libsql` package provides a synchronous sqlite3-compatible API. FastAPI runs sync route handlers in a thread pool automatically
   - What's unclear: Whether there are edge cases with WAL mode + thread pool that could cause issues under high concurrency
   - Recommendation: Use synchronous API with WAL mode for Phase 1. This is sufficient for a localhost-only single-user application. Monitor for "database locked" errors. If they appear, implement connection-per-request pattern

2. **OpenAI prompt_cache_key parameter behavior**
   - What we know: `prompt_cache_key` improves cache routing by grouping requests with the same key. Without it, routing is based on first ~256 tokens
   - What's unclear: Whether using prompt_cache_key with `store=False` (stateless mode) provides better caching than previous_response_id with `store=True`
   - Recommendation: Use `store=False` with explicit prompt_cache_key for Phase 1 validation. This aligns with user decision for local thread persistence. Validate in the caching test

3. **Prompt caching with gpt-5.3-codex specifically**
   - What we know: Prompt caching documentation lists gpt-5-codex as supported for extended 24h cache retention. The user decision says gpt-5.3-codex
   - What's unclear: Whether gpt-5.3-codex exists as a specific model variant or if it will be accessed as gpt-5-codex
   - Recommendation: Use whatever model string is available at implementation time. The caching validation test will confirm it works regardless of exact model name

## Sources

### Primary (HIGH confidence)
- [FastAPI Official JWT Tutorial](https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/) - PyJWT pattern, Depends() injection, OAuth2PasswordBearer
- [FastAPI Lifespan Events](https://fastapi.tiangolo.com/advanced/events/) - asynccontextmanager pattern for startup/shutdown
- [OpenAI Prompt Caching Guide](https://developers.openai.com/api/docs/guides/prompt-caching/) - 1024 token minimum, cached_tokens field, prompt_cache_key, auto-caching
- [Turso/libSQL Python Quickstart](https://docs.turso.tech/sdk/python/quickstart) - libsql.connect(), execute, commit, fetchall
- [Turso AI & Embeddings](https://docs.turso.tech/features/ai-and-embeddings) - F32_BLOB, vector_top_k, vector index creation
- [OpenAI Responses API Reference](https://platform.openai.com/docs/api-reference/responses) - responses.create(), previous_response_id, store, prompt_cache_retention
- [OpenAI Conversation State Guide](https://platform.openai.com/docs/guides/conversation-state) - Stateless vs stateful mode, manual context management
- [OpenAI Migrate to Responses API](https://developers.openai.com/api/docs/guides/migrate-to-responses/) - Input format, multi-turn conversation patterns

### Secondary (MEDIUM confidence)
- [Turso libsql-python GitHub](https://github.com/tursodatabase/libsql-python) - Package repository, v0.1.11
- [GitPython on PyPI](https://pypi.org/project/GitPython/) - v3.1.46, maintenance mode but actively patched
- [DeepWiki OpenAI Python SDK](https://deepwiki.com/openai/openai-python/4.2.2-conversation-and-state-management) - SDK conversation state architecture
- [FastAPI Best Practices](https://github.com/zhanymkanov/fastapi-best-practices) - Project structure, middleware patterns

### Tertiary (LOW confidence)
- gpt-5.3-codex model availability -- user specified this model but OpenAI docs reference gpt-5-codex. Exact model name needs validation at implementation time

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All libraries verified against official docs and PyPI; versions confirmed
- Architecture: HIGH - Patterns derived from official FastAPI and OpenAI documentation
- Pitfalls: HIGH - Based on known SQLite/Git concurrency issues and OpenAI caching requirements
- Database schema: MEDIUM - Schema is designed from requirements; will need iteration as implementation reveals gaps
- Prompt caching validation: MEDIUM - Architecture is sound per OpenAI docs; exact model name for gpt-5.3-codex needs runtime validation

**Research date:** 2026-02-22
**Valid until:** 2026-03-22 (30 days -- all technologies are stable)
