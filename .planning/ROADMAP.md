# Roadmap: TextingBot

## Overview

TextingBot delivers an autonomous Android texting bot that reads messages, drafts AI responses matching the user's style, and sends them after approval. The build follows the data dependency chain: database and memory foundation first, then device control agent (data producer), then texting agent (data consumer), then end-to-end integration, then progressive enhancement of memory, safety, frontend, and finally desktop packaging. Each phase delivers a coherent, verifiable capability that unblocks the next.

## Phases

**Phase Numbering:**
- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Foundation** - Database schema, FastAPI skeleton, JWT auth, markdown memory filesystem, prompt caching design (completed 2026-02-22)
- [ ] **Phase 2: Device Control Agent** - droidrun integration for reading messages, extracting data, ADB health monitoring, app allowlist
- [ ] **Phase 3: Texting Agent** - Per-person LLM threads, draft generation, memory reading, prompt caching implementation
- [ ] **Phase 4: End-to-End Loop** - Agent orchestrator, draft approval workflow, message sending, WebSocket real-time updates
- [ ] **Phase 5: LLM Auth and Frontend Shell** - ChatGPT subscription OAuth flow, PWA chat list UI, settings, frontend auth integration
- [ ] **Phase 6: Memory Depth and Search** - Full 7-file dossier system, vector search, FTS5, memory editor UI, git-backed rollback
- [ ] **Phase 7: Context Management and Style Matching** - Context compaction, short_term_facts summarization, communication style matching, media referencing
- [ ] **Phase 8: YOLO Mode and Safety** - Confidence gate, LLM safety filter, per-conversation YOLO toggle, fallback to approval queue
- [ ] **Phase 9: Desktop Packaging** - Tauri shell, PyInstaller sidecar, bundled ADB, setup wizard, system tray, cross-platform support

## Phase Details

### Phase 1: Foundation
**Goal**: The data layer, API skeleton, and memory filesystem exist and are ready for both agents to build on
**Depends on**: Nothing (first phase)
**Requirements**: MEMO-01, MEMO-04, MEMO-05, MEMO-06, MEMO-07, MEMO-08, MEMO-09, BACK-01, BACK-02, BACK-05, TEXT-09
**Success Criteria** (what must be TRUE):
  1. libSQL database accepts message inserts, person slug lookups, and read-only query transactions without error
  2. FastAPI server starts, serves a health endpoint, and rejects unauthenticated requests with 401
  3. JWT auth flow works: temp token URL generated, exchanged for access + refresh tokens, subsequent requests authenticated
  4. Per-person markdown memory directories can be created with the correct 7-file structure and are tracked by a git repository
  5. A test LLM call with the designed stable prompt prefix returns `cached_tokens > 0` on the second invocation, confirming prompt caching works
**Plans**: 4 plans

Plans:
- [ ] 01-01-PLAN.md -- Python project setup, libSQL database schema, connection layer, and fixed query system
- [ ] 01-02-PLAN.md -- FastAPI skeleton with health endpoint and JWT auth temp token exchange
- [ ] 01-03-PLAN.md -- Markdown memory filesystem with git tracking and person slug service
- [ ] 01-04-PLAN.md -- Prompt caching architecture design document and validation test

### Phase 2: Device Control Agent
**Goal**: The device control agent can connect to an Android phone, read messages from allowed apps, and store extracted data in the database
**Depends on**: Phase 1
**Requirements**: DEVC-01, DEVC-02, DEVC-04, DEVC-05, DEVC-06, DEVC-07, DEVC-08, DEVC-09, DEVC-10
**Success Criteria** (what must be TRUE):
  1. Agent connects to an Android phone via ADB and reads the accessibility tree of a target app (Tinder or WhatsApp)
  2. New messages from a conversation appear in the libSQL database with correct person slug association within one polling cycle
  3. App allowlist prevents the agent from interacting with any app not on the allowed list
  4. ADB connection drop is detected within 30 seconds and automatic reconnection succeeds without user intervention
  5. Extracted media files appear in the correct per-person media directory with proper naming convention
**Plans**: 5 plans

Plans:
- [ ] 02-01-PLAN.md -- DroidRun setup, schema migration, Pydantic extraction models, allowlist module, stealth wrapper, DroidRun config factory
- [ ] 02-02-PLAN.md -- App Cards for all 7 target apps (Instagram, Tinder, Bumble, Hinge, WhatsApp, Facebook Messenger, Telegram) with card loading module
- [ ] 02-03-PLAN.md -- DeviceAgent wrapper, message extraction pipeline with deduplication, custom DB tools, agent timestamp updates
- [ ] 02-04-PLAN.md -- Profile extraction (dating + messaging + Instagram), media extraction with LLM vision descriptions, post/story extraction
- [ ] 02-05-PLAN.md -- Persistent polling orchestrator with randomized app cycling, ADB health monitor with auto-reconnection, activity logging

### Phase 3: Texting Agent
**Goal**: The texting agent reads conversation history and person memories, then produces 4-5 contextually aware draft responses per conversation with memory updates
**Depends on**: Phase 1, Phase 2
**Requirements**: TEXT-01, TEXT-02, TEXT-03, TEXT-04, TEXT-07, TEXT-10, TEXT-11
**Success Criteria** (what must be TRUE):
  1. Given new messages in the database, the texting agent produces 4-5 draft responses with different tones/angles (3-4 matching user style + 1 wildcard)
  2. Drafts reflect information from the person's markdown dossier (agent references facts from important_facts.md in its responses)
  3. When new messages arrive before the user acts on existing drafts, the agent regenerates drafts incorporating the new messages (with debounce)
  4. The texting agent updates per-person markdown memory files (important_facts, short_term_facts) based on new conversation content via function calling tools
  5. The texting agent has no tools to insert messages, posts, or media into the database (write separation enforced)
**Plans**: 4 plans

Plans:
- [ ] 03-01-PLAN.md -- Pydantic models (DraftBatch, Draft), DB schema migration (draft_batches, drafts_v2), per-person thread manager, config extension
- [ ] 03-02-PLAN.md -- Memory update tools (dossier read/write), tool handler loop, prompt context extension (media descriptions + posts)
- [ ] 03-03-PLAN.md -- Draft generation via structured output, draft modification flow, draft API endpoints
- [ ] 03-04-PLAN.md -- Agent processing loop (two-phase: memory update then draft generation), debounce for regeneration, timestamp tracking

### Phase 4: End-to-End Loop
**Goal**: The complete read-draft-approve-send loop works: device agent reads messages, texting agent drafts responses, user approves in the UI, and device agent sends the approved message
**Depends on**: Phase 2, Phase 3
**Requirements**: DEVC-03, BACK-03, BACK-04, SAFE-01, SAFE-02
**Success Criteria** (what must be TRUE):
  1. A message received on the phone triggers draft generation and the user sees a pending draft notification in the UI within one cycle
  2. User can approve a draft and the device control agent types and sends it on the phone via StealthDriver
  3. User can edit a draft before sending, and the edited version is what gets sent
  4. User can dismiss a draft and no message is sent
  5. Both agents run as persistent async tasks that survive individual errors and restart cleanly
**Plans**: TBD

Plans:
- [ ] 04-01: Agent orchestrator with asyncio lifecycle management
- [ ] 04-02: WebSocket event hub for real-time frontend updates
- [ ] 04-03: Draft approval API endpoints (approve/edit/dismiss)
- [ ] 04-04: Device agent send capability via StealthDriver
- [ ] 04-05: Basic draft review UI (conversation view with approve/edit/dismiss)

### Phase 5: LLM Auth and Frontend Shell
**Goal**: Users authenticate with their ChatGPT subscription via OAuth, and the PWA provides a complete chat list interface for managing conversations
**Depends on**: Phase 4
**Requirements**: AUTH-01, AUTH-02, AUTH-03, AUTH-04, FRNT-01, FRNT-02, FRNT-03, FRNT-07, FRNT-08
**Success Criteria** (what must be TRUE):
  1. User completes the ChatGPT subscription OAuth login flow in the browser and the backend obtains a working API token
  2. Token refresh happens automatically when the access token expires, without user interaction
  3. Chat list view shows all active conversations with person name, last message preview, pending draft count, and last activity timestamp
  4. Tapping a conversation expands the draft review view with approve/edit/dismiss actions
  5. WebSocket connection delivers real-time updates (new messages, drafts ready, agent status changes) without page refresh
**Plans**: TBD

Plans:
- [ ] 05-01: ChatGPT subscription OAuth 2.0 + PKCE implementation
- [ ] 05-02: Token exchange and secure refresh token storage
- [ ] 05-03: Frontend OAuth login flow UI
- [ ] 05-04: PWA shell with Vite + React + shadcn/ui + Zustand
- [ ] 05-05: Chat list view with draft badges and real-time updates
- [ ] 05-06: Conversation detail view with draft approval actions

### Phase 6: Memory Depth and Search
**Goal**: The full memory system is operational with all 7 dossier files per person, vector and full-text search on messages, and user-editable memory with git rollback
**Depends on**: Phase 3
**Requirements**: MEMO-02, MEMO-03, MEMO-10, MEMO-11, TEXT-05, FRNT-04, FRNT-05
**Success Criteria** (what must be TRUE):
  1. Vector search returns semantically relevant older messages that are beyond the current context window
  2. Full-text search finds messages by keyword across all conversations
  3. User can view and edit any markdown memory file for any person through the UI
  4. User can view git history of memory changes and rollback to a previous version through the UI
  5. short_term_facts.md is automatically summarized and truncated when it exceeds a size threshold
**Plans**: TBD

Plans:
- [ ] 06-01: libSQL vector search with F32_BLOB and embeddings pipeline
- [ ] 06-02: FTS5 full-text search on messages and posts
- [ ] 06-03: Full 7-file dossier system with short_term_facts summarization
- [ ] 06-04: Memory editor UI (view and edit markdown files)
- [ ] 06-05: Git history and rollback UI
- [ ] 06-06: Media-to-memory file referencing

### Phase 7: Context Management and Style Matching
**Goal**: The texting agent handles long-running conversations gracefully through context compaction and produces responses that match the user's personal communication style
**Depends on**: Phase 3, Phase 6
**Requirements**: TEXT-06, TEXT-08, FRNT-06
**Success Criteria** (what must be TRUE):
  1. When a conversation thread approaches the context limit, compaction triggers automatically and the agent continues without error
  2. After compaction, the agent re-reads memory markdown files and maintains awareness of previously established facts
  3. Responses match the user's communication style (abbreviations, emoji usage, sentence length, tone) as defined in me/communication_style.md
  4. User can configure app allowlist, YOLO mode toggles, and confidence thresholds through the settings UI
**Plans**: TBD

Plans:
- [ ] 07-01: Context compaction integration with /responses/compact
- [ ] 07-02: Post-compaction memory re-read pipeline
- [ ] 07-03: Communication style matching (me/ and per-person specific styles)
- [ ] 07-04: Settings UI (allowlist management, YOLO toggles, thresholds)

### Phase 8: YOLO Mode and Safety
**Goal**: Users can enable automatic response sending per conversation with two-layer safety (confidence gate + LLM filter) and transparent fallback to manual approval
**Depends on**: Phase 4, Phase 7
**Requirements**: SAFE-03, SAFE-04, SAFE-05, SAFE-06
**Success Criteria** (what must be TRUE):
  1. User can enable YOLO mode for a specific conversation and the bot auto-sends responses without manual approval
  2. When the confidence score is below the user-configured threshold, the response falls back to the approval queue instead of sending
  3. A separate LLM safety filter catches problematic content and blocks auto-sending, falling back to approval
  4. User can review what YOLO mode sent after the fact in the conversation view
**Plans**: TBD

Plans:
- [ ] 08-01: Confidence scoring system for draft responses
- [ ] 08-02: LLM safety filter (separate call to evaluate draft content)
- [ ] 08-03: YOLO mode per-conversation toggle with fallback logic
- [ ] 08-04: YOLO sent-message review UI

### Phase 9: Desktop Packaging
**Goal**: Non-technical users can install TextingBot as a desktop app, set up their Android phone with a guided wizard, and run the bot from the system tray
**Depends on**: All previous phases
**Requirements**: DESK-01, DESK-02, DESK-03, DESK-04, DESK-05, DESK-06, DESK-07
**Success Criteria** (what must be TRUE):
  1. User downloads a single installer and the app launches with no additional setup beyond the Android phone connection
  2. Guided wizard walks the user through enabling USB debugging with clear, non-technical instructions
  3. App runs in the system tray and continues operating when the window is closed
  4. System tray generates a temp token URL that opens the PWA in the browser with authentication
  5. The app works on both Windows and macOS without requiring separate ADB installation
**Plans**: TBD

Plans:
- [ ] 09-01: Tauri desktop shell with system tray
- [ ] 09-02: PyInstaller sidecar for Python backend
- [ ] 09-03: Bundled ADB binaries and USB driver handling
- [ ] 09-04: Guided ADB/USB debugging setup wizard
- [ ] 09-05: System tray temp token URL generation
- [ ] 09-06: Cross-platform build and testing (Windows + macOS)
- [ ] 09-07: Local network access as advanced setting

## Progress

**Execution Order:**
Phases execute in numeric order: 1 -> 2 -> 3 -> 4 -> 5 -> 6 -> 7 -> 8 -> 9

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 0/4 | Complete    | 2026-02-22 |
| 2. Device Control Agent | 0/5 | Not started | - |
| 3. Texting Agent | 0/4 | Not started | - |
| 4. End-to-End Loop | 0/5 | Not started | - |
| 5. LLM Auth and Frontend Shell | 0/6 | Not started | - |
| 6. Memory Depth and Search | 0/6 | Not started | - |
| 7. Context Management and Style Matching | 0/4 | Not started | - |
| 8. YOLO Mode and Safety | 0/4 | Not started | - |
| 9. Desktop Packaging | 0/7 | Not started | - |
