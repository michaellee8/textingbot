# TextingBot

## What This Is

An autonomous texting bot that controls an Android phone via ADB to handle conversations in dating and messaging apps. It reads incoming messages, drafts AI-generated responses that match the user's communication style, and sends them after approval — or automatically in YOLO mode. Packaged as a desktop app with a browser-based PWA interface, targeting non-technical users.

## Core Value

The bot sounds like you, runs without effort, and never forgets anything about the people you're talking to — so conversations stay alive and feel natural even when you're too busy to text.

## Requirements

### Validated

<!-- Shipped and confirmed valuable. -->

(None yet — ship to validate)

### Active

- [ ] Device control agent reads messages and posts from any allowed Android app via droidrun/ADB
- [ ] Device control agent extracts and stores messages, posts, and media into libSQL database
- [ ] Texting agent drafts 2-3 response suggestions per conversation using GPT-5.3-codex
- [ ] User approves, edits, or dismisses draft responses before sending
- [ ] YOLO mode auto-sends responses with confidence gate + LLM safety filter
- [ ] Programmatic app allowlist blocks agent from interacting with non-allowed apps
- [ ] Hybrid memory system: libSQL vector DB (messages, posts, embeddings) + markdown files (per-person dossiers)
- [ ] Full-text search and vector search on message/post content for conversation context retrieval
- [ ] Per-person markdown memory: important_facts, short_term_facts, important_dates, personality, preferences, communication_style, specific_communication_style
- [ ] Media extraction and storage per person (append-only, not deletable by agent)
- [ ] Git-backed markdown memories for user rollback
- [ ] Agent DB access is append-only for writes, read-only transactions for queries
- [ ] PWA frontend (Vite + shadcn/ui + Zustand) with chat list view showing pending drafts
- [ ] Desktop app (Electron/Tauri) runs Python backend in system tray
- [ ] Auth flow: system tray generates single-use temp token URL → browser exchanges for refresh + auth JWT → stored in IndexedDB
- [ ] Guided wizard for ADB/USB debugging setup for non-technical users
- [ ] Prompt caching as critical architecture concern across all LLM calls
- [ ] OpenAI context compaction (/response/compact) when conversation thread approaches context limit
- [ ] Memory markdown files re-read by texting agent after context compaction
- [ ] Person slug system (fixed, never renamed) with username/name mapping in database
- [ ] User can edit all memory markdown files through the UI

### Out of Scope

- Group chat support — complexity too high for v1, 1:1 conversations only
- Other LLM providers — GPT-5.3-codex via ChatGPT subscription only, no others support third-party app access through subscription
- Go/Rust backend rewrite — keeping Python to use droidrun directly
- Mobile companion app — browser PWA on localhost is the interface
- Remote/cloud access — desktop-only by default, local network as advanced setting
- Video/voice message handling — text-based conversations only

## Context

**DroidRun (reference: `references/droidrun/`):** Python framework for LLM-driven Android UI automation via ADB + accessibility tree. Uses Manager/Executor agent pattern with LlamaIndex. Has StealthDriver for curved swipes and word-by-word typing. Designed for single-run task completion — needs wrapping for persistent bot operation. Generic across all apps via accessibility tree, with optional per-app guidance via App Cards system.

**Two-agent architecture:**
- **Device Control Agent** (droidrun-based): Navigates apps, reads screens, extracts messages/posts/media into DB, sends approved messages. Has tools to add DB rows and media files. Does NOT draft responses.
- **Texting Agent**: Maintains LLM thread per person. Receives new messages from DB, manages markdown memories, produces 2-3 draft responses per conversation. Has tools to update memory files and draft responses. Does NOT interact with device or add messages/posts to DB.

**Memory architecture:**
- **libSQL vector DB**: All messages, posts, media references. Full-text + embedding-based vector search. Append-only writes, dynamic read queries in read transactions.
- **Markdown files** (`{memory_root}/{person_slug}/`): Human-readable dossiers per person. Git-tracked for rollback. Agent can edit but not delete files.
- **Media** (`{memory_root}/{person_slug}/medias/`): Photos from conversations/posts. Append-only, git-ignored. Named `{date}-{time}-{short-description}`.

**Prompt caching strategy:** Critical for cost control with GPT-5.3-codex. Architecture must be designed around stable prompt prefixes, with conversation-specific content appended. OpenAI /response/compact used when threads approach context limits, followed by re-reading memory files.

**Target apps:** Tinder, Bumble, Hinge, WhatsApp, Facebook, Instagram, iMessage/SMS — and any other app with standard Android UI accessibility.

## Constraints

- **LLM Provider**: OpenAI GPT-5.3-codex only, accessed via ChatGPT subscription OAuth — no direct API billing
- **Device Control**: Python/droidrun, requires ADB over USB (wireless ADB not in v1 scope)
- **Packaging**: Must be installable by non-technical users — desktop app with bundled ADB binaries, guided setup wizard
- **Security**: Backend requires JWT auth, temp token exchange flow, no plaintext credentials
- **Data Safety**: Agent cannot delete DB rows or media files; markdown changes are git-tracked for rollback
- **Privacy**: All data stays local (localhost by default), no cloud sync

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Keep Python backend | DroidRun is deeply Python (async, LlamaIndex, adbutils); rewriting to Go/Rust not worth the effort | — Pending |
| GPT-5.3-codex via ChatGPT subscription | Reduces cost, lets users reuse existing subscriptions | — Pending |
| Electron/Tauri for desktop wrapper | Need system tray, process management, and cross-platform support for non-technical users | — Pending |
| Two separate agents (device + texting) | Clean separation of concerns; device agent shouldn't draft messages, texting agent shouldn't touch device | — Pending |
| libSQL with vector search | Single DB for messages + embeddings; full-text + vector search without external services | — Pending |
| Git-backed markdown memories | User can rollback agent mistakes; familiar tooling for versioning | — Pending |
| Append-only DB writes for agents | Prevents accidental data loss; agent tools use fixed INSERT queries | — Pending |
| Confidence gate + LLM safety filter for YOLO | Two-layer safety: confidence scoring + separate LLM call to catch problematic messages | — Pending |
| Chat list view as primary UX | Most intuitive for messaging context; see all conversations, tap to review drafts | — Pending |
| Temp token → JWT exchange auth | Single-use URL with 5min expiry, exchanges for long-lived refresh + auth tokens in browser | — Pending |

---
*Last updated: 2026-02-22 after initialization*
