# Requirements: TextingBot

**Defined:** 2026-02-22
**Core Value:** The bot sounds like you, runs without effort, and never forgets anything about the people you're talking to

## v1 Requirements

Requirements for initial release. Each maps to roadmap phases.

### Device Control

- [ ] **DEVC-01**: Device control agent reads new messages from any allowed Android app via droidrun/ADB accessibility tree
- [ ] **DEVC-02**: Device control agent extracts and stores messages into libSQL database with person slug association
- [ ] **DEVC-03**: Device control agent sends approved/auto-approved messages on the user's behalf via droidrun
- [ ] **DEVC-04**: Device control agent extracts posts and profile data from dating/social apps and stores in database
- [ ] **DEVC-05**: Device control agent extracts media (photos) from conversations and profiles into append-only per-person media directory
- [ ] **DEVC-06**: Programmatic app allowlist blocks agent from interacting with non-allowed apps; agent is blocked when device runs a disallowed app
- [ ] **DEVC-07**: StealthDriver enabled for human-like behavior: Bezier curve swipes, word-by-word typing with random delays, randomized tap coordinates within element bounds
- [ ] **DEVC-08**: App Cards authored for initial target apps: Tinder, Bumble, Hinge, WhatsApp, Instagram, Facebook Messenger, Telegram
- [ ] **DEVC-09**: ADB health monitoring with automatic reconnection for persistent 24/7 operation (droidrun designed for single-task, needs wrapping)
- [ ] **DEVC-10**: Device control agent marks new messages as available for texting agent to respond

### Memory System

- [x] **MEMO-01**: libSQL vector-enabled database stores all messages and posts with person slug association
- [ ] **MEMO-02**: Full-text search (FTS5) on message and post content for conversation context retrieval
- [ ] **MEMO-03**: Embedding-based vector search on message content using libSQL F32_BLOB and vector_top_k
- [x] **MEMO-04**: Per-person markdown dossier directory with fixed slug (never renamed): important_facts.md, short_term_facts.md, important_dates.md, personality.md, preferences.md, communication_style.md, specific_communication_style.md
- [x] **MEMO-05**: User's own memory directory (`me/`) with communication_style.md, personality.md, preferences.md (no specific_communication_style.md)
- [x] **MEMO-06**: Media stored in `{person_slug}/medias/` with `{date}-{time}-{short-description}` naming; append-only, agent cannot delete
- [x] **MEMO-07**: Username/display name to person slug mapping maintained in database; slug is immutable even if person changes username
- [x] **MEMO-08**: Markdown memory directory is a git repo; agent has limited git tools (stage + commit only, no destructive operations)
- [x] **MEMO-09**: Agent DB writes use fixed INSERT queries (append-only); read operations use dynamic queries inside read transactions
- [ ] **MEMO-10**: short_term_facts.md is summarized and truncated regularly to limit context window usage
- [ ] **MEMO-11**: Database messages and markdown memories can reference media files by filename

### Texting Agent

- [ ] **TEXT-01**: Texting agent maintains an LLM thread per person using GPT-5.3-codex via OpenAI Responses API
- [ ] **TEXT-02**: Texting agent produces 2-3 draft response suggestions per conversation with different tones/angles
- [ ] **TEXT-03**: New messages arriving before user picks drafts cause the agent to re-receive messages and reproduce drafts
- [ ] **TEXT-04**: Texting agent reads per-person markdown dossiers and `me/` dossier to generate contextually aware, personality-matching responses
- [ ] **TEXT-05**: Texting agent uses vector + full-text search to retrieve relevant older messages beyond the context window for establishing past facts
- [ ] **TEXT-06**: Communication style matching: agent reads `me/communication_style.md` and `{person}/specific_communication_style.md` to sound like the user
- [ ] **TEXT-07**: Texting agent updates per-person markdown memories (important_facts, short_term_facts, etc.) based on new conversation content
- [ ] **TEXT-08**: Context compaction via OpenAI /response/compact when thread approaches context limit; memory markdown files re-read after compaction
- [x] **TEXT-09**: Prompt caching architecture: stable prompt prefix (system instruction, user style, person dossier, tools) with dynamic suffix (recent messages, task)
- [ ] **TEXT-10**: Texting agent does NOT have tools to add messages/posts/media to DB — only device control agent has those
- [ ] **TEXT-11**: Texting agent's last active timestamp stored in DB; all new DB items after timestamp are fed to the agent thread

### LLM Authentication

- [ ] **AUTH-01**: OpenAI ChatGPT subscription OAuth 2.0 + PKCE flow for user authentication (same mechanism as Codex CLI / OpenClaw)
- [ ] **AUTH-02**: RFC 8693 token exchange to derive OpenAI API key from ChatGPT subscription ID token
- [ ] **AUTH-03**: Refresh token stored securely; automatic token refresh when access token expires
- [ ] **AUTH-04**: Guided OAuth login flow in the frontend UI for non-technical users

### Safety & YOLO

- [ ] **SAFE-01**: Default mode: draft-and-approve — bot reads messages and drafts responses but does NOT send without user approval
- [ ] **SAFE-02**: User can approve, edit then send, or dismiss each draft response
- [ ] **SAFE-03**: YOLO mode available per-conversation: auto-sends responses without user approval
- [ ] **SAFE-04**: Confidence gate in YOLO mode: auto-send only when AI confidence exceeds user-configurable threshold
- [ ] **SAFE-05**: LLM safety filter in YOLO mode: separate LLM call to catch problematic content before auto-sending
- [ ] **SAFE-06**: YOLO mode falls back to approval queue when confidence gate or safety filter fails

### Frontend

- [ ] **FRNT-01**: PWA built with Vite + React + shadcn/ui + Zustand
- [ ] **FRNT-02**: Chat list view as primary screen: all active conversations with person name/avatar, last message preview, pending draft count badge, last activity timestamp
- [ ] **FRNT-03**: Tap conversation to expand draft review view with approve/edit/dismiss actions
- [ ] **FRNT-04**: Memory editor: user can view and edit all markdown memory files per person through the UI
- [ ] **FRNT-05**: Git history/rollback UI for memory files
- [ ] **FRNT-06**: Settings UI: app allowlist management, YOLO mode toggle per conversation, confidence threshold
- [ ] **FRNT-07**: OpenAI OAuth login flow integrated in frontend
- [ ] **FRNT-08**: WebSocket connection for real-time updates (new messages, draft ready, agent status)

### Backend API

- [x] **BACK-01**: FastAPI server exposing REST + WebSocket endpoints
- [x] **BACK-02**: JWT auth: system tray generates single-use temp token URL (5min expiry), browser exchanges for refresh + auth JWT stored in IndexedDB
- [ ] **BACK-03**: Agent orchestrator manages both device control and texting agents as persistent async tasks on FastAPI lifespan
- [ ] **BACK-04**: WebSocket event hub for real-time frontend updates
- [x] **BACK-05**: SQLite/libSQL database with schema for messages, posts, media references, person slugs, username mappings, agent timestamps

### Desktop Packaging

- [ ] **DESK-01**: Tauri desktop app wrapping the Python backend (PyInstaller sidecar) and PWA frontend
- [ ] **DESK-02**: System tray operation: app minimizes to tray, runs backend in background
- [ ] **DESK-03**: System tray UI generates temp token URL for browser access
- [ ] **DESK-04**: Bundled ADB binaries included in the installer (no separate ADB install required)
- [ ] **DESK-05**: Guided step-by-step wizard for enabling USB debugging on user's Android phone (with screenshots/instructions)
- [ ] **DESK-06**: Cross-platform support (Windows + macOS minimum)
- [ ] **DESK-07**: Local network access as advanced setting (desktop-only by default)

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### Extended Apps
- **EXTD-01**: Community App Cards contribution system for adding new app support
- **EXTD-02**: Wireless ADB support (one-time USB setup, then wireless)

### Group Chat
- **GRPC-01**: Group chat message reading and context tracking
- **GRPC-02**: Group chat response drafting with multi-person awareness

### Advanced
- **ADVN-01**: Auto-swiping/matching in dating apps
- **ADVN-02**: Sentiment analysis dashboard and conversation analytics
- **ADVN-03**: Voice/video message transcription and handling
- **ADVN-04**: Remote access via tunnel/port forwarding

## Out of Scope

Explicitly excluded. Documented to prevent scope creep.

| Feature | Reason |
|---------|--------|
| Multi-LLM provider support | GPT-5.3-codex via ChatGPT subscription only; no other provider supports third-party OAuth access through subscription |
| Go/Rust backend rewrite | DroidRun is deeply Python; rewriting loses droidrun updates and wastes months on infrastructure |
| Cloud sync / remote hosting | Local-only privacy is a core differentiator; cloud exposure risks sensitive dating data |
| Voice cloning / voice messages | Massive scope expansion with ethical/legal concerns; text-only for v1 |
| Custom LLM fine-tuning | ChatGPT subscription doesn't support fine-tuned models; prompt engineering with style files is sufficient |
| Calendar integration | Bot can draft messages proposing dates; actual calendar management is over-scoped |
| Profile optimization / photo enhancement | Different problem domain; users can use specialized tools (ROAST, YourMove) |
| Mobile companion app | PWA on localhost is the interface; no native mobile app |
| Real-time push to phone | Phone is being controlled by bot; notifications to it create UX confusion |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| DEVC-01 | Phase 2 | Pending |
| DEVC-02 | Phase 2 | Pending |
| DEVC-03 | Phase 4 | Pending |
| DEVC-04 | Phase 2 | Pending |
| DEVC-05 | Phase 2 | Pending |
| DEVC-06 | Phase 2 | Pending |
| DEVC-07 | Phase 2 | Pending |
| DEVC-08 | Phase 2 | Pending |
| DEVC-09 | Phase 2 | Pending |
| DEVC-10 | Phase 2 | Pending |
| MEMO-01 | Phase 1 | Complete |
| MEMO-02 | Phase 6 | Pending |
| MEMO-03 | Phase 6 | Pending |
| MEMO-04 | Phase 1 | Complete |
| MEMO-05 | Phase 1 | Complete |
| MEMO-06 | Phase 1 | Complete |
| MEMO-07 | Phase 1 | Complete |
| MEMO-08 | Phase 1 | Complete |
| MEMO-09 | Phase 1 | Complete |
| MEMO-10 | Phase 6 | Pending |
| MEMO-11 | Phase 6 | Pending |
| TEXT-01 | Phase 3 | Pending |
| TEXT-02 | Phase 3 | Pending |
| TEXT-03 | Phase 3 | Pending |
| TEXT-04 | Phase 3 | Pending |
| TEXT-05 | Phase 6 | Pending |
| TEXT-06 | Phase 7 | Pending |
| TEXT-07 | Phase 3 | Pending |
| TEXT-08 | Phase 7 | Pending |
| TEXT-09 | Phase 1 | Complete |
| TEXT-10 | Phase 3 | Pending |
| TEXT-11 | Phase 3 | Pending |
| AUTH-01 | Phase 5 | Pending |
| AUTH-02 | Phase 5 | Pending |
| AUTH-03 | Phase 5 | Pending |
| AUTH-04 | Phase 5 | Pending |
| SAFE-01 | Phase 4 | Pending |
| SAFE-02 | Phase 4 | Pending |
| SAFE-03 | Phase 8 | Pending |
| SAFE-04 | Phase 8 | Pending |
| SAFE-05 | Phase 8 | Pending |
| SAFE-06 | Phase 8 | Pending |
| FRNT-01 | Phase 5 | Pending |
| FRNT-02 | Phase 5 | Pending |
| FRNT-03 | Phase 5 | Pending |
| FRNT-04 | Phase 6 | Pending |
| FRNT-05 | Phase 6 | Pending |
| FRNT-06 | Phase 7 | Pending |
| FRNT-07 | Phase 5 | Pending |
| FRNT-08 | Phase 5 | Pending |
| BACK-01 | Phase 1 | Complete |
| BACK-02 | Phase 1 | Complete |
| BACK-03 | Phase 4 | Pending |
| BACK-04 | Phase 4 | Pending |
| BACK-05 | Phase 1 | Complete |
| DESK-01 | Phase 9 | Pending |
| DESK-02 | Phase 9 | Pending |
| DESK-03 | Phase 9 | Pending |
| DESK-04 | Phase 9 | Pending |
| DESK-05 | Phase 9 | Pending |
| DESK-06 | Phase 9 | Pending |
| DESK-07 | Phase 9 | Pending |

**Coverage:**
- v1 requirements: 62 total
- Mapped to phases: 62
- Unmapped: 0

---
*Requirements defined: 2026-02-22*
*Last updated: 2026-02-22 after roadmap creation*
