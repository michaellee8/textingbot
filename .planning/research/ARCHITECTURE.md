# Architecture Research

**Domain:** Autonomous Android texting bot with dual-agent AI, hybrid memory, desktop packaging
**Researched:** 2026-02-22
**Confidence:** MEDIUM-HIGH (core patterns well-understood; OpenAI subscription OAuth access is LOW confidence and needs validation)

## System Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│                      Desktop Shell (Tauri v2)                        │
│  ┌──────────────────────────┐  ┌──────────────────────────────────┐  │
│  │  System Tray Controller  │  │  Webview (PWA Frontend)          │  │
│  │  - Start/stop backend    │  │  - Vite + React + shadcn/ui     │  │
│  │  - Generate auth URL     │  │  - Zustand state management     │  │
│  │  - ADB status indicator  │  │  - Chat list + draft review UI  │  │
│  └──────────┬───────────────┘  └──────────────┬───────────────────┘  │
│             │ spawn sidecar                    │ HTTP/WS localhost    │
└─────────────┼──────────────────────────────────┼─────────────────────┘
              │                                  │
┌─────────────▼──────────────────────────────────▼─────────────────────┐
│                    FastAPI Backend (Python sidecar)                    │
│                                                                       │
│  ┌─────────────────┐  ┌──────────────────┐  ┌─────────────────────┐  │
│  │   REST API       │  │  WebSocket Hub   │  │  Auth Middleware    │  │
│  │   /conversations │  │  /ws/events      │  │  JWT validation     │  │
│  │   /drafts        │  │  real-time push  │  │  temp token exchange│  │
│  │   /memory        │  │  agent status    │  │                     │  │
│  │   /settings      │  │                  │  │                     │  │
│  └────────┬─────────┘  └────────┬─────────┘  └─────────────────────┘  │
│           │                     │                                      │
│  ┌────────▼─────────────────────▼────────────────────────────────────┐│
│  │                    Agent Orchestrator                              ││
│  │  - Manages agent lifecycle (start, stop, pause)                   ││
│  │  - Coordinates device agent <-> texting agent via DB events       ││
│  │  - Runs persistent asyncio tasks on FastAPI lifespan              ││
│  │  - Enforces app allowlist before device agent activation          ││
│  ├───────────────────────────┬───────────────────────────────────────┤│
│  │                           │                                       ││
│  │  ┌───────────────────┐    │    ┌─────────────────────────────┐   ││
│  │  │ Device Control     │    │    │ Texting Agent               │   ││
│  │  │ Agent              │    │    │                             │   ││
│  │  │ (droidrun-based)   │    │    │ - One LLM thread per person│   ││
│  │  │                    │    │    │ - Reads new msgs from DB   │   ││
│  │  │ - Navigates apps   │    │    │ - Updates markdown memory  │   ││
│  │  │ - Reads screens    │    │    │ - Produces 2-3 draft       │   ││
│  │  │ - Extracts msgs    │    │    │   responses per convo      │   ││
│  │  │ - Sends approved   │    │    │ - Context compaction when  │   ││
│  │  │   messages         │    │    │   thread approaches limit  │   ││
│  │  │ - Stores media     │    │    │ - Re-reads memory after    │   ││
│  │  │                    │    │    │   compaction               │   ││
│  │  │ Tools:             │    │    │                             │   ││
│  │  │  - insert_message  │    │    │ Tools:                     │   ││
│  │  │  - insert_post     │    │    │  - update_memory_file      │   ││
│  │  │  - insert_media    │    │    │  - read_memory_file        │   ││
│  │  │  - send_message    │    │    │  - search_messages (FTS)   │   ││
│  │  │  - read_screen     │    │    │  - search_similar (vector) │   ││
│  │  │                    │    │    │  - submit_drafts           │   ││
│  │  └────────┬───────────┘    │    └──────────────┬──────────────┘   ││
│  │           │                │                   │                   ││
│  └───────────┼────────────────┼───────────────────┼──────────────────┘│
│              │                │                   │                    │
│  ┌───────────▼────────────────▼───────────────────▼──────────────────┐│
│  │                        Data Layer                                  ││
│  │                                                                    ││
│  │  ┌──────────────────────┐    ┌─────────────────────────────────┐  ││
│  │  │  libSQL Database     │    │  Markdown Memory (Git-tracked)  │  ││
│  │  │                      │    │                                 │  ││
│  │  │  - messages table    │    │  {memory_root}/                 │  ││
│  │  │  - posts table       │    │    {person-slug}/               │  ││
│  │  │  - persons table     │    │      important_facts.md         │  ││
│  │  │  - drafts table      │    │      short_term_facts.md        │  ││
│  │  │  - media_refs table  │    │      important_dates.md         │  ││
│  │  │  - embeddings (vec)  │    │      personality.md             │  ││
│  │  │  - FTS5 indexes      │    │      preferences.md             │  ││
│  │  │  - vector indexes    │    │      communication_style.md     │  ││
│  │  │                      │    │      specific_comm_style.md     │  ││
│  │  └──────────────────────┘    │      medias/ (git-ignored)      │  ││
│  │                              │                                 │  ││
│  │  ┌──────────────────────┐    └─────────────────────────────────┘  ││
│  │  │  ADB Connection      │                                         ││
│  │  │  (via adbutils)      │                                         ││
│  │  │  - USB connected     │                                         ││
│  │  │  - Android device    │                                         ││
│  │  └──────────────────────┘                                         ││
│  └────────────────────────────────────────────────────────────────────┘│
└───────────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| Tauri Desktop Shell | Window management, system tray, sidecar lifecycle, auth URL generation | Tauri v2 with Rust glue code, PyInstaller-compiled Python sidecar |
| PWA Frontend | Chat list UI, draft approval, memory editing, settings, setup wizard | Vite + React + shadcn/ui + Zustand, runs in Tauri webview or standalone browser |
| FastAPI Backend | API server, agent orchestration, auth, WebSocket event hub | FastAPI with uvicorn, persistent asyncio tasks for agent loops |
| Agent Orchestrator | Lifecycle management for both agents, DB-mediated coordination | Python module within backend, uses asyncio tasks on FastAPI lifespan |
| Device Control Agent | Read screens, extract messages/posts/media, send approved messages | Droidrun DroidAgent wrapper with custom tools for DB inserts |
| Texting Agent | Maintain per-person LLM threads, manage memory, produce draft responses | OpenAI Responses API client with prompt caching, custom Python class |
| libSQL Database | Message/post storage, vector search, full-text search, draft queue | libSQL with F32_BLOB vector columns, FTS5, append-only agent writes |
| Markdown Memory | Human-readable per-person dossiers, git-tracked for rollback | Filesystem markdown files, gitpython for commit/rollback |
| ADB Connection | Physical Android device communication | adbutils (async), managed by device control agent |

## Recommended Project Structure

```
textingbot/
├── src-tauri/                    # Tauri desktop wrapper
│   ├── src/
│   │   └── main.rs              # Sidecar spawn, system tray, auth URL
│   ├── bin/
│   │   └── backend/             # PyInstaller-compiled backend binary
│   ├── capabilities/
│   │   └── default.json         # Sidecar execution permissions
│   └── tauri.conf.json          # Bundle config, sidecar paths
│
├── frontend/                     # Vite PWA
│   ├── src/
│   │   ├── components/          # shadcn/ui components
│   │   │   ├── chat-list/       # Conversation list with draft indicators
│   │   │   ├── conversation/    # Single conversation view + draft approval
│   │   │   ├── memory-editor/   # Markdown memory viewer/editor
│   │   │   └── setup-wizard/    # ADB setup flow for non-technical users
│   │   ├── stores/              # Zustand stores
│   │   │   ├── conversations.ts # Conversation list, drafts, messages
│   │   │   ├── agents.ts        # Agent status (running/stopped/error)
│   │   │   └── auth.ts          # JWT tokens, auth state
│   │   ├── hooks/               # React hooks
│   │   │   └── useWebSocket.ts  # WebSocket connection for real-time events
│   │   ├── api/                 # API client (fetch wrapper with JWT)
│   │   └── App.tsx
│   ├── public/
│   │   └── manifest.json        # PWA manifest
│   └── vite.config.ts           # PWA plugin config
│
├── backend/                      # Python FastAPI backend
│   ├── main.py                  # FastAPI app, lifespan, CORS, middleware
│   ├── api/                     # Route handlers
│   │   ├── conversations.py     # GET conversations, GET messages
│   │   ├── drafts.py            # GET/POST/DELETE drafts, approve/dismiss
│   │   ├── memory.py            # GET/PUT memory files per person
│   │   ├── agents.py            # Start/stop agents, status, settings
│   │   ├── auth.py              # Token exchange, refresh
│   │   └── setup.py             # ADB setup status, wizard endpoints
│   ├── agents/                  # Agent implementations
│   │   ├── orchestrator.py      # Agent lifecycle, coordination loop
│   │   ├── device_agent.py      # Droidrun wrapper with custom tools
│   │   ├── texting_agent.py     # Per-person LLM thread management
│   │   └── tools/               # Agent tool definitions
│   │       ├── db_write.py      # insert_message, insert_post, insert_media
│   │       ├── db_read.py       # search_messages, search_similar, read queries
│   │       ├── memory.py        # read/update markdown memory files
│   │       ├── drafts.py        # submit_drafts tool for texting agent
│   │       └── send.py          # send_message tool for device agent
│   ├── db/                      # Database layer
│   │   ├── connection.py        # libSQL connection, async client
│   │   ├── schema.py            # Table definitions, migrations
│   │   ├── queries.py           # Parameterized queries (append-only inserts)
│   │   └── vector.py            # Embedding generation, vector search helpers
│   ├── memory/                  # Markdown memory management
│   │   ├── filesystem.py        # Read/write markdown files
│   │   ├── git.py               # Git commit, history, rollback
│   │   └── schemas.py           # Memory file structure validation
│   ├── auth/                    # Authentication
│   │   ├── jwt.py               # JWT creation, validation, refresh
│   │   └── temp_token.py        # Single-use temp token generation
│   ├── config/                  # App configuration
│   │   ├── settings.py          # Pydantic settings model
│   │   └── app_cards/           # Droidrun app cards for target apps
│   │       ├── tinder.md
│   │       ├── bumble.md
│   │       ├── whatsapp.md
│   │       └── app_cards.json
│   └── pyproject.toml           # Dependencies
│
├── memory/                       # Git-tracked memory root (runtime data)
│   ├── .git/
│   ├── me/                      # User's own profile
│   │   ├── communication_style.md
│   │   └── ...
│   └── {person-slug}/           # Per-person directories (created at runtime)
│
└── data/                         # Runtime data directory
    ├── textingbot.db            # libSQL database file
    └── adb/                     # Bundled ADB binaries
```

### Structure Rationale

- **src-tauri/:** Thin Rust shell. Its only job is spawning the Python sidecar, managing the system tray icon, and generating the initial auth URL. All logic lives in Python.
- **frontend/:** Standalone PWA that communicates with backend over localhost HTTP/WS. Can run in Tauri webview or any browser. This decoupling means frontend development does not require Tauri installed.
- **backend/:** The core of the system. FastAPI serves the API, manages agent lifecycles via asyncio tasks, and owns all data access. Compiled to a single binary via PyInstaller for distribution.
- **backend/agents/:** Clean separation between the orchestrator (coordination), device agent (droidrun wrapper), and texting agent (LLM threads). Each agent has distinct tool sets with no overlap.
- **backend/db/:** All database access goes through parameterized queries. Agent write operations use fixed INSERT statements. Agent read operations use read-only transactions. This is the enforcement boundary for append-only safety.
- **memory/:** Separate git repo for markdown files. Isolated from the main project git. Agent commits go here; user can browse history and rollback via UI or git CLI.

## Architectural Patterns

### Pattern 1: DB-Mediated Agent Coordination

**What:** The device control agent and texting agent never communicate directly. They coordinate through the libSQL database: the device agent writes new messages, the texting agent polls for unprocessed messages, produces drafts, and the device agent reads approved drafts to send.

**When to use:** Always. This is the core coordination mechanism.

**Trade-offs:** Slight latency (polling interval) vs. clean decoupling. The agents can crash and restart independently without losing state. No shared memory or message passing complexity.

**Example:**
```python
# Device agent custom tool: writes a new message to DB
async def insert_message(
    person_slug: str,
    content: str,
    direction: str,  # "incoming" | "outgoing"
    app_source: str,
    timestamp: str,
    **kwargs
) -> str:
    """Insert a new message into the database."""
    async with get_db() as db:
        await db.execute(
            """INSERT INTO messages (person_slug, content, direction,
               app_source, timestamp, processed_by_texting_agent)
               VALUES (?, ?, ?, ?, ?, 0)""",
            [person_slug, content, direction, app_source, timestamp]
        )
        await db.commit()
    return f"Message stored for {person_slug}"


# Texting agent poll loop (in orchestrator)
async def texting_agent_loop():
    while running:
        # Find conversations with unprocessed incoming messages
        unprocessed = await db.execute(
            """SELECT DISTINCT person_slug FROM messages
               WHERE direction = 'incoming'
               AND processed_by_texting_agent = 0"""
        )
        for row in unprocessed:
            await texting_agent.process_conversation(row["person_slug"])
        await asyncio.sleep(POLL_INTERVAL_SECONDS)  # 2-5 seconds
```

### Pattern 2: Persistent Asyncio Agent Tasks on FastAPI Lifespan

**What:** Both agents run as long-lived asyncio tasks created during FastAPI's lifespan context. The orchestrator manages their lifecycle (start, stop, restart on error). This avoids external task queues (Celery) while keeping everything in-process.

**When to use:** For this project's single-user, single-machine architecture. If this were multi-user or distributed, you would need Celery or similar.

**Trade-offs:** Simple deployment (single process) vs. no horizontal scaling. Acceptable because this is a localhost-only, single-user application.

**Example:**
```python
from contextlib import asynccontextmanager
from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: initialize DB, start agent orchestrator
    await init_database()
    orchestrator = AgentOrchestrator()
    app.state.orchestrator = orchestrator
    await orchestrator.start()

    yield  # App runs here

    # Shutdown: stop agents gracefully
    await orchestrator.stop()
    await close_database()

app = FastAPI(lifespan=lifespan)
```

### Pattern 3: Stable Prompt Prefix for Cache Hits

**What:** Structure all LLM prompts so the system instruction, tool definitions, user communication style, and person dossier (from markdown memory files) form a stable prefix. Only the recent message history and current task are appended at the end. This maximizes OpenAI prompt cache hits (up to 90% cost reduction on cached tokens).

**When to use:** Every LLM call in the texting agent. The device control agent's prompts (via droidrun) also benefit but are less controllable.

**Trade-offs:** Requires discipline in prompt construction. After context compaction, the prefix changes and cache breaks temporarily. Re-reading memory files after compaction rebuilds a new cacheable prefix.

**Example:**
```python
# Texting agent prompt structure (ordered for cache stability):
# 1. System instruction (static) - CACHED
# 2. User's communication_style.md (rarely changes) - CACHED
# 3. Person's dossier files (changes slowly) - CACHED
# 4. Tool definitions (static) - CACHED
# --- cache boundary typically falls here ---
# 5. Recent message history (changes every turn) - NOT CACHED
# 6. Current task: "Draft 2-3 responses to the latest message"

prompt_prefix = [
    {"role": "system", "content": SYSTEM_INSTRUCTION},
    {"role": "system", "content": f"Your communication style:\n{user_comm_style}"},
    {"role": "system", "content": f"Person dossier:\n{person_dossier}"},
]
# Append conversation-specific content after prefix
prompt = prompt_prefix + recent_messages + [current_task]
```

### Pattern 4: Append-Only Write Safety via Fixed SQL

**What:** Agent tool functions use hardcoded INSERT statements, never accepting raw SQL for writes. Read operations use dynamic SQL but execute inside read-only transactions. This makes it impossible for an LLM hallucination to cause data deletion.

**When to use:** All agent-database interactions.

**Trade-offs:** Less flexible agent writes (must define each INSERT upfront) vs. data safety. The agent can read anything it needs via dynamic queries, so flexibility is preserved where it matters.

**Example:**
```python
# SAFE: Fixed insert (device agent tool)
async def insert_post(person_slug: str, content: str, app_source: str,
                      timestamp: str, **kwargs) -> str:
    await db.execute(
        "INSERT INTO posts (person_slug, content, app_source, timestamp) "
        "VALUES (?, ?, ?, ?)",
        [person_slug, content, app_source, timestamp]
    )
    return "Post stored"

# SAFE: Dynamic read in read-only transaction (texting agent tool)
async def search_messages(query: str, person_slug: str, **kwargs) -> str:
    async with db.transaction(read_only=True):
        results = await db.execute(query, [person_slug])
    return format_results(results)
```

### Pattern 5: WebSocket Event Hub for Real-Time UI

**What:** A single WebSocket connection from the frontend receives all real-time events: new messages detected, drafts ready for review, agent status changes, device screenshots. The frontend uses REST for commands (approve draft, edit memory) and WebSocket for push notifications.

**When to use:** All frontend-backend real-time communication.

**Trade-offs:** WebSocket adds connection management complexity vs. SSE which is simpler but unidirectional. WebSocket chosen because the frontend also needs to send agent control commands with low latency.

**Example:**
```python
# Backend WebSocket hub
@app.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    await websocket.accept()
    event_queue = asyncio.Queue()
    app.state.orchestrator.subscribe(event_queue)
    try:
        while True:
            event = await event_queue.get()
            await websocket.send_json(event.dict())
    except WebSocketDisconnect:
        app.state.orchestrator.unsubscribe(event_queue)
```

## Data Flow

### Primary Flow: Incoming Message to Sent Response

This is the critical path through the entire system. Every component participates.

```
Android Device (e.g., Tinder)
    │
    │  [1] New message appears on screen
    ▼
Device Control Agent (droidrun)
    │  [2] Reads accessibility tree, extracts message text + sender
    │  [3] Calls insert_message tool → INSERT INTO messages (append-only)
    │  [4] Extracts media if present → saves to {person}/medias/
    ▼
libSQL Database
    │  [5] New row: processed_by_texting_agent = 0
    ▼
Agent Orchestrator (poll loop)
    │  [6] Detects unprocessed messages for person_slug
    │  [7] Triggers texting agent for that person
    ▼
Texting Agent
    │  [8] Loads person's LLM thread (or creates new one)
    │  [9] Reads markdown memory files (dossier) for prompt prefix
    │  [10] Fetches recent messages from DB for context
    │  [11] If thread approaching context limit:
    │       → calls /responses/compact
    │       → re-reads memory files to rebuild prefix
    │  [12] Calls OpenAI Responses API with cached prefix + new messages
    │  [13] Agent decides: update memory files? (calls update_memory_file)
    │  [14] Agent produces 2-3 draft responses
    │  [15] Calls submit_drafts tool → INSERT INTO drafts
    ▼
libSQL Database
    │  [16] Drafts stored with person_slug, status = 'pending'
    ▼
WebSocket Event Hub
    │  [17] Pushes "drafts_ready" event to frontend
    ▼
PWA Frontend
    │  [18] Shows notification badge on conversation
    │  [19] User opens conversation, sees draft suggestions
    │  [20] User taps "approve" (or edits then approves)
    │  [21] POST /api/drafts/{id}/approve → updates draft status
    ▼
FastAPI Backend
    │  [22] Marks draft as approved in DB
    │  [23] Notifies orchestrator: "approved draft for person_slug"
    ▼
Agent Orchestrator
    │  [24] Queues send task for device control agent
    ▼
Device Control Agent (droidrun)
    │  [25] Opens correct app, navigates to conversation
    │  [26] Types approved message using StealthDriver (word-by-word)
    │  [27] Sends message
    │  [28] Calls insert_message tool with direction = "outgoing"
    ▼
libSQL Database
    │  [29] Outgoing message stored
    ▼
WebSocket Event Hub
    │  [30] Pushes "message_sent" event to frontend
    ▼
PWA Frontend
    [31] Updates conversation view with sent message
```

### YOLO Mode Flow (Auto-Send)

Same as above except steps 18-21 are replaced:

```
    │  [15b] If YOLO mode enabled for this person:
    │        → Confidence gate: score draft confidence (0-1)
    │        → If confidence >= threshold (e.g., 0.8):
    │            → LLM safety filter: separate call to check for problematic content
    │            → If passes safety: auto-approve draft, skip to step [22]
    │            → If fails safety: hold for manual review (normal flow)
    │        → If confidence < threshold: hold for manual review
```

### Auth Flow: Desktop App to Browser

```
Tauri System Tray
    │  [1] User clicks "Open in Browser"
    │  [2] System tray generates single-use temp token (5min expiry)
    │  [3] Constructs URL: http://localhost:PORT/auth?token=TEMP_TOKEN
    │  [4] Opens system browser with URL
    ▼
Browser → FastAPI /auth/exchange
    │  [5] POST with temp token
    │  [6] Server validates temp token (single-use, not expired)
    │  [7] Returns { access_token: JWT, refresh_token: JWT }
    │  [8] Browser stores tokens in IndexedDB (not localStorage)
    ▼
PWA Frontend
    [9] All subsequent API calls include Authorization: Bearer {access_token}
    [10] Refresh token used to get new access token when expired
```

### Key Data Flows

1. **Message ingestion:** Device agent screen read -> DB insert (append-only) -> orchestrator poll -> texting agent notification
2. **Draft production:** Texting agent LLM call -> draft inserts -> WebSocket push -> frontend display
3. **Draft approval:** Frontend POST -> DB update -> orchestrator notification -> device agent send -> DB insert (outgoing)
4. **Memory update:** Texting agent tool call -> filesystem write -> git auto-commit
5. **Memory edit (user):** Frontend PUT /memory -> filesystem write -> git commit with user attribution

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| 1 user, 1 device (v1 target) | Monolith: single FastAPI process with in-process asyncio agents. libSQL as local file. All on localhost. This is the only scale that matters for v1. |
| 1 user, multiple devices | Multiple device agents sharing one DB. Orchestrator manages device-agent instances. Minor refactor to agent lifecycle. |
| Power user (100+ conversations) | DB query optimization: ensure FTS5 and vector indexes are efficient. Consider batching texting agent runs. Prompt cache becomes critical for cost. |

### Scaling Priorities

1. **First bottleneck: LLM cost.** With dozens of conversations, the texting agent makes many API calls. Prompt caching is the primary mitigation. Context compaction prevents runaway token usage. This is an architecture concern from day one, not an optimization.
2. **Second bottleneck: Device agent speed.** Droidrun operates at ~4fps for screen reads. Navigating between apps and conversations takes real-world time (seconds per switch). Batching multiple reads per app session is critical -- do not switch apps between every message.

## Anti-Patterns

### Anti-Pattern 1: Direct Agent Communication

**What people do:** Have the device agent call the texting agent directly, or share an in-memory queue between them.
**Why it is wrong:** Tight coupling. If one agent crashes, it takes down the other. State is lost on restart. Cannot inspect or replay interactions.
**Do this instead:** Use the database as the coordination layer. Both agents read from and write to the DB independently. The orchestrator polls for state changes. This provides durability, debuggability, and independent restartability.

### Anti-Pattern 2: Dynamic SQL for Agent Writes

**What people do:** Let the LLM construct arbitrary SQL INSERT/UPDATE/DELETE statements.
**Why it is wrong:** LLM hallucinations can corrupt or delete data. The agent might decide to "clean up" old messages or "fix" a record. Even with guardrails, one bad query can destroy conversation history.
**Do this instead:** Fixed parameterized INSERT statements only. The agent provides parameter values, never SQL. Read queries can be dynamic but run in read-only transactions.

### Anti-Pattern 3: Single LLM Thread for All Conversations

**What people do:** Use one LLM context for all people the bot talks to, switching between conversations within the same thread.
**Why it is wrong:** Context pollution between conversations. Person A's details leak into Person B's responses. Prompt caching breaks because the context changes dramatically with each switch. Context limit hit much faster.
**Do this instead:** One independent LLM thread (Responses API conversation) per person. Each thread has its own prompt prefix with that person's dossier. Threads are cheap -- the cost is in tokens, which are managed by prompt caching and compaction.

### Anti-Pattern 4: Storing Conversation State in Memory Only

**What people do:** Keep the texting agent's per-person state only in Python objects. If the process restarts, all conversation context is lost.
**Why it is wrong:** The texting agent is a long-running process that will inevitably restart. Losing all per-person LLM thread state forces expensive re-creation.
**Do this instead:** Persist the Responses API `previous_response_id` (or equivalent thread identifier) per person in the database. On restart, the agent can resume the existing thread. Markdown memory files provide durable context that survives any restart.

### Anti-Pattern 5: Coupling Frontend to Agent Internals

**What people do:** Have the frontend directly invoke droidrun or OpenAI APIs, or expose agent-internal events on the REST API.
**Why it is wrong:** Frontend becomes dependent on agent implementation details. Changing the LLM provider or device framework requires frontend changes.
**Do this instead:** The frontend only knows about conversations, messages, drafts, and memory files. It never sees droidrun events, LLM tokens, or agent internal state. The WebSocket hub translates agent events into UI-meaningful events (drafts_ready, message_sent, agent_error).

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| OpenAI Responses API | HTTP client in texting agent | Prompt caching requires stable prefix ordering. Context compaction via compact_threshold parameter. Using GPT-5.3-codex via ChatGPT subscription OAuth -- this access pattern needs validation (LOW confidence). |
| Android Device (ADB) | adbutils via droidrun | USB connection only in v1. Droidrun's Portal APK must be installed. StealthDriver for human-like typing. |
| Git (memory backup) | gitpython or subprocess | Separate git repo in memory/ directory. Agent has limited git operations (add + commit only). User has full git access for rollback. |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| Tauri shell <-> Python backend | Process spawn (sidecar) + HTTP health check | Tauri spawns PyInstaller binary. Health check endpoint confirms backend is ready before opening webview. |
| Frontend <-> Backend | REST (commands) + WebSocket (events) | JWT auth on all requests. CORS configured for localhost only. |
| Backend API <-> Agent Orchestrator | In-process Python calls | Orchestrator is instantiated in FastAPI lifespan. API routes call orchestrator methods directly. |
| Agent Orchestrator <-> Device Agent | Asyncio task management + DB state | Orchestrator creates/monitors droidrun DroidAgent asyncio tasks. Agent reads/writes DB. |
| Agent Orchestrator <-> Texting Agent | Asyncio task management + DB state | Orchestrator triggers texting agent when new messages detected. Agent reads/writes DB + memory files. |
| Device Agent <-> libSQL | Append-only inserts via custom tools | Fixed INSERT queries only. Agent never sees raw SQL interface. |
| Texting Agent <-> libSQL | Dynamic reads (read-only txn) + fixed inserts for drafts | Read queries can be dynamic for search. Draft inserts are fixed. |
| Texting Agent <-> Markdown Memory | Filesystem read/write via tools | Agent writes go through tool functions that enforce path constraints (memory root only, no deletion). |

## Build Order Implications (for Roadmap)

The architecture has clear dependency chains that dictate build order:

```
Phase 1: Foundation (no agents yet)
  ├── libSQL schema + connection layer
  ├── FastAPI skeleton with auth
  ├── Memory filesystem structure + git init
  └── Frontend shell with auth flow

Phase 2: Device Agent (read-only first)
  ├── Droidrun integration + custom tools
  ├── App cards for target apps
  ├── Message/post extraction → DB inserts
  └── Media extraction → filesystem

Phase 3: Texting Agent
  ├── Per-person LLM thread management
  ├── Prompt prefix construction (cache-optimized)
  ├── Memory file read/write tools
  ├── Draft production pipeline
  └── Context compaction integration

Phase 4: End-to-End Flow
  ├── Agent orchestrator (coordination loop)
  ├── WebSocket event hub
  ├── Draft approval UI + flow
  └── Device agent send capability

Phase 5: Safety & Polish
  ├── YOLO mode (confidence gate + safety filter)
  ├── App allowlist enforcement
  ├── Setup wizard for ADB
  └── Desktop packaging (Tauri + PyInstaller)
```

**Rationale:** The DB and memory layer must exist before any agent can work. The device agent is simpler (droidrun provides most functionality) and produces the data the texting agent consumes. The texting agent depends on having real message data to test against. End-to-end flow requires both agents. Safety and packaging are last because they layer on top of working functionality.

**Critical path:** libSQL schema -> device agent message extraction -> texting agent draft production -> draft approval flow. Everything else branches off this spine.

## Sources

- Droidrun v5 documentation (local reference: `references/droidrun/docs/v5/`)  -- HIGH confidence
- [OpenAI Prompt Caching Guide](https://developers.openai.com/api/docs/guides/prompt-caching/) -- HIGH confidence
- [OpenAI Context Compaction Guide](https://developers.openai.com/api/docs/guides/compaction/) -- HIGH confidence
- [Turso libSQL Vector Search](https://turso.tech/vector) -- MEDIUM confidence (Python API less documented than JS)
- [Tauri v2 Sidecar Documentation](https://v2.tauri.app/develop/sidecar/) -- HIGH confidence
- [Tauri v2 + Python FastAPI Sidecar Example](https://github.com/dieharders/example-tauri-v2-python-server-sidecar) -- MEDIUM confidence (community example)
- [FastAPI WebSocket Documentation](https://fastapi.tiangolo.com/advanced/websockets/) -- HIGH confidence
- [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/) -- HIGH confidence
- [Microsoft AI Agent Orchestration Patterns](https://learn.microsoft.com/en-us/azure/architecture/ai-ml/guide/ai-agent-design-patterns) -- MEDIUM confidence (general patterns)
- OpenAI ChatGPT subscription API access -- LOW confidence (conflicting information; ChatGPT Plus does not include API access per official docs, subscription OAuth for third-party apps needs direct validation)

---
*Architecture research for: Autonomous Android texting bot with dual-agent AI*
*Researched: 2026-02-22*
