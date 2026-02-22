# External Integrations

**Analysis Date:** 2026-02-22

> NOTE: This codebase is pre-implementation. All integrations below are derived
> from `docs/ROUGH_IDEA_20260222.md`. No source files exist yet.

## APIs & External Services

**LLM / AI:**
- OpenAI API (GPT-5.3-codex / responses API)
  - SDK/Client: `openai` Python package + pydantic-ai wrapper
  - Auth: OpenAI OAuth via ChatGPT subscription (not API key billing); allows users to reuse existing ChatGPT subscriptions
  - Usage: Primary LLM for both the device control agent and the texting agent
  - Special: `/response/compact` endpoint used for context compaction when conversation thread approaches context limit
  - Prompt caching is a critical design requirement — architecture must maximize cache hits

**Android Device Control:**
- ADB (Android Debug Bridge)
  - SDK/Client: `droidrun` Python library (modified for human behavior emulation)
  - Auth: USB or Wi-Fi ADB pairing; no remote credentials
  - Usage: Screen reading, UI interaction, message sending on behalf of user
  - Modification: droidrun adapted from testing mode to bot/automation mode with human-like interaction timing

## Data Storage

**Databases:**
- libSQL (vector-enabled SQLite, Turso-compatible)
  - Connection: Local file path or Turso URL (env var, TBD naming)
  - Client: `libsql-client` (Python) or compatible driver
  - Purpose: Centralized store for all messages recognized from conversations, social media / dating app posts, person-slug mappings, conversation metadata, agent thread timestamps
  - Capabilities required: Full-text search (FTS5) on message content AND embedding-based vector search on message content
  - Agent access model: Agents may only INSERT rows via fixed SQL templates; SELECT queries are dynamic but run inside read-only transactions; agents cannot DELETE or UPDATE

**File Storage (Memory System):**
- Local filesystem — Markdown memory directory
  - Location: `{memory_root_dir}/` (configurable via env var)
  - Structure per person: `{slug}/important_facts.md`, `short_term_facts.md`, `important_dates.md`, `personality.md`, `preferences.md`, `communication_style.md`, `specific_communication_style.md`
  - Structure for user: `me/communication_style.md`, etc.
  - Media: `{slug}/medias/{date}-{time}-{short-description}.*` — agent can add/read but NOT delete; ignored by git
  - Versioning: Entire memory directory treated as a git repo; agents limited to `git add` and `git commit` only

**Caching:**
- Prompt caching via OpenAI API (native) — critical architecture requirement
- No additional external cache service planned

## Authentication & Identity

**Auth Provider:**
- Custom JWT (signed)
  - Implementation: Backend generates a signed JWT auth token; user receives a pre-built URL containing the token; opening URL in browser grants access to the frontend
  - Secret: JWT signing secret stored in backend environment config
  - Purpose: Secure localhost access — prevents other local processes from accessing the backend API

**App Allowlist (Safety Safeguard):**
- Programmatic allowlist stored in backend config/database
- Device control agent blocked from interacting with apps not on the allowlist
- Default mode: Read-only (read messages and profiles; do not send)
- Message response queue: Agent suggests 2–3 responses per conversation; user approves or modifies before sending
- YOLO mode: Agent sends messages automatically without user approval

## Monitoring & Observability

**Error Tracking:**
- Not specified

**Logs:**
- Not specified; FastAPI default logging expected initially

## CI/CD & Deployment

**Hosting:**
- Localhost only — backend FastAPI server + frontend PWA served from same host machine
- No cloud hosting planned; designed for personal/local use

**Distribution:**
- Self-contained installable package including bundled ADB binaries
- Target: non-technical users; ADB setup handled automatically by the application

**CI Pipeline:**
- Not specified

## Environment Configuration

**Required env vars (planned — not yet defined in code):**
- OpenAI OAuth credentials / token
- JWT signing secret
- ADB device connection config (IP/USB)
- Memory root directory path (`MEMORY_ROOT_DIR`)
- libSQL database path or URL

**Secrets location:**
- `.env` file (not yet present); never committed to git

## Webhooks & Callbacks

**Incoming:**
- None — system is polling-based via ADB screen capture/UI inspection, not push-based

**Outgoing:**
- None — all interactions are device-local via ADB

---

*Integration audit: 2026-02-22 — pre-implementation, derived from docs/ROUGH_IDEA_20260222.md*
