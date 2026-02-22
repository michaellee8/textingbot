# Architecture

**Analysis Date:** 2026-02-22

## Pattern Overview

**Overall:** Pre-implementation greenfield project with embedded AI workflow tooling

**Key Characteristics:**
- No application source code exists yet — the repo is in the design/planning phase
- The only running code is the GSD (Get Shit Done) Claude Code workflow system installed under `.claude/`
- The intended application is a two-process system: a backend (Python or Go/Rust) + a PWA frontend
- All architecture described below represents the **planned system** as documented in `docs/ROUGH_IDEA_20260222.md`

---

## Planned Application Architecture

### Overall Pattern: Dual-Agent, Event-Driven Local Server

The application is designed around two cooperating AI agents operating on a locally-hosted server stack:

1. **Device Control Agent** — controls an Android phone over ADB, reads messages and social media, stores data
2. **Texting Agent** — maintains per-person conversation threads, manages memory, drafts responses

These agents communicate indirectly through a shared database. The frontend controls and monitors both via a local FastAPI (or equivalent Go/Rust) HTTP server.

---

## Planned Layers

**Android Control Layer:**
- Purpose: Operate an Android phone over ADB — read messages/posts, simulate human input, extract media
- Technology: droidrun (Python) or equivalent reimplementation in Go/Rust
- Depends on: ADB binary, device via USB/WiFi
- Used by: Device Control Agent

**Device Control Agent:**
- Purpose: Observe new messages/posts from the phone, write them to the database, trigger the Texting Agent pipeline
- Contains: Read tools (ADB screen reader), fixed-schema write tools for database, limited git commit tools for memory
- Does NOT have: tools to delete DB rows, tools to send messages directly
- Used by: Backend process scheduler

**Texting Agent:**
- Purpose: Maintain a persistent LLM thread per human contact; read new DB items; manage markdown memory files; produce message drafts
- Contains: Memory read/update tools, response draft writer
- Does NOT have: DB write tools for messages/posts/media (only Device Control Agent can add those)
- Used by: Backend scheduler; drafts surface to frontend for user approval

**Backend Server Layer:**
- Purpose: Expose a FastAPI (or Go/Rust HTTP) API consumed by the frontend; orchestrate both agents; manage auth
- Technology: Python + FastAPI + PydanticAI, or Go/Rust reimplementation
- Auth: JWT signed token; user must obtain token to access the local web UI
- Location (planned): `backend/` (not yet created)

**Database Layer:**
- Purpose: Central store for all messages, posts, media references, person slugs, agent timestamps
- Technology: libsql with vector extension (enables both full-text and embedding-based search)
- Write access: Device Control Agent only (fixed SQL templates, no dynamic writes)
- Read access: Texting Agent (dynamic read-only queries inside read transactions)
- Location (planned): `data/` or similar (not yet created)

**Markdown Memory System:**
- Purpose: Per-person and per-user dossier files editable by both agents and the user via the UI
- Structure: `{memory_root}/{person-slug}/` containing `important_facts.md`, `short_term_facts.md`, `important_dates.md`, `personality.md`, `preferences.md`, `communication_style.md`, `specific_communication_style.md`; plus `medias/` directory
- Git-backed: Memory root treated as a git repo; agents can only `git add` and `git commit`, never destructive ops
- Edited by: Texting Agent (memory update tools); user via frontend UI
- Location (planned): Configurable `memory_root_dir`

**Frontend Layer:**
- Purpose: Browser-based control panel for non-technical users — setup flows, conversation queue, approval UI, yolo mode toggle
- Technology: Vite PWA + shadcn/ui + Zustand
- Communicates with: Backend HTTP API (JWT authenticated)
- Location (planned): `frontend/` (not yet created)

---

## Data Flow

**New Message Received (approval mode):**

1. Android phone receives message in a dating/messaging app
2. Device Control Agent detects new message via ADB screen reader
3. Agent stores message and any media into libsql database using fixed write query
4. Agent marks conversation as awaiting response
5. Texting Agent's scheduler detects new DB items after its `last_active` timestamp
6. Texting Agent adds new items to its LLM thread (prompt caching optimized)
7. Texting Agent reads relevant markdown memory files and vector-searches DB for context
8. Agent produces 2–3 draft responses, stores them in DB
9. Frontend displays draft responses to user with approve/edit/reject UI
10. On approval, Device Control Agent sends message via ADB and logs sent message to DB

**New Message Received (yolo mode):**

Same as above except step 9–10 happen automatically without user approval.

**Context Compaction:**

1. Texting Agent thread approaches context limit
2. Agent calls OpenAI `/response/compact` endpoint
3. After compaction, agent re-reads markdown memory files to restore key facts
4. Normal operation resumes

**State Management:**
- Persistent state: libsql database + markdown memory files on disk
- In-memory state: LLM thread per human contact (maintained by Texting Agent process)
- Agent timestamps: `last_active` stored in DB (not writable by agents — backend manages this)

---

## Key Abstractions

**Person Slug:**
- Purpose: Stable, permanent identifier for each human the user interacts with (e.g., `henry-1234`, `candy-5567`; `me` for the user themselves)
- Critical constraint: Must never be renamed even if the person's username changes
- Implementation: Slug-to-name/username mapping table in libsql

**Programmatic App Allowlist:**
- Purpose: Prevent the agent from interacting with the phone when a non-approved app is in the foreground
- Default: Read-only mode (no sending)
- Configured by: User via frontend UI

**Response Queue:**
- Purpose: Buffer between Texting Agent drafts and actual message sending
- States: `draft` → `approved` → `sent` (or `draft` → `auto-send` in yolo mode)
- Approval: User or yolo mode bypass

**Memory Tier:**
- Purpose: Distinguish importance of facts to control LLM context consumption
- Tiers: Important facts (markdown, long-lived) / Short-term facts (markdown, pruned regularly) / Recent messages (DB, always in context window)

**Prompt Caching:**
- Purpose: Reduce OpenAI API cost on long-running per-person threads
- Design constraint: Architecture must be designed with caching in mind; markdown memory files are re-read after compaction

---

## Entry Points

**Backend Server (planned):**
- Location: `backend/main.py` or `backend/main.go` (not yet created)
- Triggers: Process startup by user
- Responsibilities: Start FastAPI/HTTP server, initialize DB, spawn agent schedulers, serve frontend build

**Frontend Dev Server (planned):**
- Location: `frontend/src/main.ts` or similar (not yet created)
- Triggers: `npm run dev` or served from backend in production
- Responsibilities: Render PWA, connect to backend API, manage approval queue UI

**GSD Workflow Entry (existing):**
- Location: `.claude/commands/gsd/` (slash commands)
- Triggers: User types `/gsd:<command>` in Claude Code
- Responsibilities: Orchestrate planning, execution, and verification of development phases

---

## Error Handling

**Planned Strategy:** Not yet defined (no application code exists)

**Design intent from spec:**
- Agent tools use fixed SQL templates to prevent accidental deletes
- DB read operations run inside read transactions to prevent accidental writes
- Media files are not deletable by agents
- Git operations are restricted to add + commit only

---

## Cross-Cutting Concerns

**Authentication:**
- Backend requires JWT signed token
- User obtains a pre-signed URL to open in browser (designed for non-technical users)

**Logging:**
- Not yet defined (no application code)

**Validation:**
- Not yet defined (no application code)

**Packaging:**
- Production build must be a self-contained binary including ADB binaries
- Designed to install easily for non-technical users

**Prompt Caching:**
- Identified as a critical architectural constraint throughout the system design
- Must be considered when structuring agent tool calls and memory reads

---

## GSD Workflow System (existing, operational)

The `.claude/` directory contains a fully operational AI development workflow system (GSD v1.20.5) that orchestrates Claude Code agents for planning and executing development work. This is not application code — it is the development tooling.

**Key components:**
- `.claude/get-shit-done/bin/gsd-tools.cjs` — compiled CJS tool binary (~190KB), handles state management, git integration, phase tracking
- `.claude/get-shit-done/workflows/` — workflow definitions (markdown) for each `/gsd:*` command
- `.claude/get-shit-done/templates/` — document templates for `.planning/` files
- `.claude/agents/` — sub-agent definitions (gsd-codebase-mapper, gsd-executor, gsd-planner, etc.)
- `.claude/commands/gsd/` — slash command definitions consumed by Claude Code
- `.claude/hooks/gsd-check-update.js` — session-start hook checking for GSD npm updates
- `.claude/hooks/gsd-statusline.js` — statusline hook showing model, task, context usage

---

*Architecture analysis: 2026-02-22*
*Update when major patterns change or application implementation begins*
