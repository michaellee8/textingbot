# Project Research Summary

**Project:** TextingBot — Autonomous Android Texting Bot with AI Conversation Management
**Domain:** AI agentic automation, Android device control, dating/messaging app assistant
**Researched:** 2026-02-22
**Confidence:** MEDIUM (individual components well-researched; novel dual-agent composition and critical cost model assumption require early hands-on validation)

## Executive Summary

TextingBot occupies an unexploited competitive intersection: full Android device control via ADB combined with a deep per-person memory system and human-in-the-loop approval workflow. No existing competitor does all three. YourMove and Winggg offer AI suggestions but require manual copy-paste. CupidBot and OxMarco's AI-dating-helper offer device automation but have no persistent memory and no user oversight. TextingBot's defensible moat is the hybrid memory architecture — per-person markdown dossiers (git-backed, user-editable) plus libSQL vector search — which produces responses that improve over time and are harder for competitors to replicate than "better prompts."

The recommended build approach centers on a local-first, two-agent Python backend (FastAPI) coordinated through a shared database. The device control agent (built on droidrun) reads and sends messages via ADB; the texting agent (OpenAI Responses API, called directly) maintains per-person LLM threads and produces 2-3 draft responses. The agents never communicate directly — libSQL is the sole coordination layer, providing durability, debuggability, and independent restartability. The frontend is a React PWA (Vite + shadcn/ui) that runs inside a Tauri 2.x desktop shell, with a Python sidecar bundled via PyInstaller for non-technical users. Each component individually follows well-established patterns; the novel part is the orchestration that ties them together into a persistent bot.

The single most critical pre-development finding is that the project's original assumption — that GPT-5.3-codex can be accessed "via ChatGPT subscription OAuth" — is architecturally impossible. OpenAI's ChatGPT subscription and API billing are entirely separate systems; a standalone Python backend cannot make inference calls billed to a user's subscription. This must be resolved before any development begins, as it changes the cost model, user story, and financial viability of the product. The second most critical risk is ADB connection fragility: droidrun was designed for single-task sessions, not 24/7 persistent operation, and USB connections drop silently after screen lock, cable wiggle, or power management events. Both risks have clear mitigations, but they must be addressed in the earliest phases, not retrofitted later.

## Key Findings

### Recommended Stack

The backend is Python 3.12 with FastAPI, droidrun (pinned at 0.5.0.dev6), OpenAI Python SDK 2.21.x, and libSQL for vector-capable local storage. Two separate LLM integration patterns are required and must not be mixed: droidrun uses LlamaIndex 0.14.4 internally for the device control agent, while the texting agent must use the OpenAI SDK directly against the Responses API (with `previous_response_id` chaining and `/responses/compact`). The frontend is React 19 + Vite 6 + shadcn/ui + Zustand (client state) + TanStack Query (server state), all running in a Tauri 2.x desktop shell that spawns the PyInstaller-compiled backend as a sidecar. Version pinning is non-negotiable: droidrun is pre-1.0 with breaking changes expected, LlamaIndex is pinned by droidrun and must not be upgraded independently, and the deprecated `libsql-client` and `libsql-experimental` packages must be avoided — use the `libsql` package instead.

**Core technologies:**
- Python 3.12 + FastAPI: async-native API server, uvicorn, WebSocket support for real-time draft events
- droidrun 0.5.0.dev6 (pinned): ADB-based Android device control with StealthDriver (Bezier curves, word-by-word typing, randomized delays) for human-like interactions
- OpenAI Responses API via Python SDK 2.21.x: `previous_response_id` chaining, automatic prompt caching, `/responses/compact` for long-running conversations — used directly by texting agent, NOT through LlamaIndex
- libSQL 0.1.11: SQLite-compatible local DB with native F32_BLOB vector search (`vector_top_k()`) and FTS5; the `libsql` package (not deprecated `libsql-client`)
- Tauri 2.10.x + PyInstaller 6.19.x: 10x smaller bundle than Electron (~10MB vs 100MB+), native system tray, sidecar spawning for the Python backend binary
- React 19 + Zustand 5 + TanStack Query 5: SPA without SSR overhead (localhost app has no SSR benefit); Zustand for client state, TanStack Query for server state
- shadcn/ui (Feb 2026) + Tailwind 4: code-generated components (not an npm package); use unified `radix-ui` package, not individual `@radix-ui/react-*` packages

**What NOT to use (confirmed):**
- `libsql-client` / `libsql-experimental`: deprecated as of June 2025
- Chat Completions API: lacks `previous_response_id`, worse caching than Responses API
- PydanticAI: second agent framework adds complexity; use OpenAI SDK directly
- Electron: 100MB+ bundle, 250MB+ RAM for what is a single-window system tray app
- Next.js / Remix: SSR is pointless on localhost; adds hydration/routing complexity with no benefit
- ChromaDB / Pinecone / Qdrant: external vector services are overkill for a local-only, single-user app

### Expected Features

Research identified a clear feature dependency chain. The entire product stands on reliable ADB-based message extraction — without that, nothing else works. The texting agent depends on both the database (conversation history) AND the markdown memory system (stable personality/fact context) to produce quality drafts. YOLO mode is only safe to ship after users have built trust through the manual approval workflow.

**Must have (table stakes — v1 launch):**
- Message reading and extraction via ADB (Tinder + WhatsApp minimum) — core capability; everything builds on this
- AI response draft generation (2-3 options per conversation with different tones) — standard expectation from any AI texting tool
- Human-in-the-loop approval workflow (approve/edit/dismiss) — essential trust mechanism; must precede any automation
- Message sending via device control agent — closes the read-draft-approve-send loop
- App allowlist — non-negotiable safety boundary; block by default, allow explicitly
- libSQL message storage with person slug identity tracking — durable data pipeline; slug never changes even if username changes
- Per-person markdown memory (minimum: important_facts + communication_style) — differentiator that must be in from day one
- Prompt caching architecture — must be designed from the start; retrofitting requires rewriting all LLM integration
- Basic chat list PWA UI with draft badges — primary UX pattern users understand intuitively
- Basic JWT authentication — minimum security for a bot controlling private conversations

**Should have (competitive — v1.x after core loop is validated):**
- Full 7-file dossier system per person (important_facts, short_term_facts, important_dates, personality, preferences, communication_style, specific_communication_style)
- Vector search (F32_BLOB + vector_top_k()) and FTS5 on messages — required when conversations exceed context window
- YOLO mode with confidence gate AND separate LLM safety filter (two-layer, opt-in per conversation, never default)
- Git-backed memory rollback with UI — key trust-building feature; addresses "what if the bot remembered something wrong?"
- User-editable memory UI — direct transparency into what the bot knows about each person
- Context compaction (`/responses/compact`) with memory file re-read after compaction
- Multi-app support (Bumble, Hinge, Instagram DMs, Facebook Messenger) via additional App Cards
- Proper JWT auth flow (temp token URL from system tray, exchange for refresh + access tokens, IndexedDB storage)
- Communication style matching refinement using me/communication_style.md and per-person specific_communication_style.md
- Media extraction and storage per person (append-only, git-ignored)

**Defer (v2+):**
- Desktop packaging (Tauri + bundled ADB + setup wizard) — early adopters can run from source; defer until product-market fit
- System tray operation with background process management — defer alongside packaging
- Stealth behavior per-app tuning — defer until ban signals are observed in the wild
- Community App Cards contribution system — defer until user base exists to contribute
- Group chat support — fundamentally different architecture; defer indefinitely

**Anti-features to avoid entirely:**
- Automatic swiping/matching: highest ban risk, subjective visual preference, destroys ELO if wrong
- Multi-LLM provider support: subscription billing constraint + prompt engineering complexity for no clear gain
- Voice/video message handling: speech-to-text/TTS/voice-cloning pipeline + legal risks in dating context
- Cloud sync / remote access: destroys the local-first privacy positioning and explodes security surface
- Calendar integration, analytics dashboards, model fine-tuning: wrong product category

### Architecture Approach

The system is a local-only monolith with clean internal boundaries. Tauri (thin Rust shell) spawns the PyInstaller-compiled Python backend as a sidecar. The React PWA communicates with FastAPI over localhost HTTP (REST for commands) and WebSocket (push events). FastAPI runs both agents as long-lived asyncio tasks on its lifespan context. The two agents coordinate exclusively through the libSQL database — never through direct calls or shared in-process state. All agent write operations use fixed parameterized INSERT statements only; never dynamic SQL. This makes LLM hallucinations incapable of deleting or corrupting data.

**Major components:**
1. Tauri Desktop Shell — system tray, sidecar lifecycle management, initial auth URL generation; intentionally thin Rust layer
2. PWA Frontend (React + Zustand + TanStack Query) — chat list, draft approval, memory editor, settings; communicates over localhost HTTP/WS only
3. FastAPI Backend — REST API routes, agent orchestrator, JWT auth, WebSocket event hub; the core of the system
4. Agent Orchestrator — asyncio task lifecycle for both agents, DB poll loop for unprocessed messages, coordinates via DB state transitions
5. Device Control Agent (droidrun) — reads accessibility tree, extracts messages/posts/media via append-only DB inserts, sends approved messages using StealthDriver
6. Texting Agent (OpenAI Responses API) — one LLM thread per person via `previous_response_id`, reads markdown memory for stable prompt prefix, produces 2-3 drafts, updates memory files after each session
7. libSQL Database — append-only message/post storage, F32_BLOB vector search, FTS5 full-text search, draft queue with status tracking
8. Markdown Memory (git-tracked, separate repo) — per-person dossiers in 7 files, human-readable/editable, git-backed for rollback; memory/ directory is a separate git repo from the main project

**Critical prompt prefix ordering for cache hits:**
```
[System instructions - STATIC] -> [Tool definitions - STATIC] -> [User style file - changes rarely] -> [Person dossier - changes slowly] -> [Recent messages - changes every turn]
```
Any dynamic value inserted before the stable prefix invalidates the entire cache. Monitor `cached_tokens` in every API response; if it stays at 0, caching is broken.

### Critical Pitfalls

1. **ChatGPT subscription cannot fund a standalone third-party app** — OpenAI's ChatGPT subscriptions and API billing are completely separate systems. A standalone Python backend cannot make inference calls billed to a user's ChatGPT Plus/Pro subscription. The Apps SDK works in the opposite direction (ChatGPT calls your MCP tools). Resolve in Phase 0 before writing any code; this changes the entire cost model and user story.

2. **LLM cost explosion from broken prompt caching** — OpenAI caches on exact prefix matches of 1024+ tokens. Any dynamic value (timestamp, name, counter) inserted before the stable instructions invalidates the entire cache. At $1.75/1M input tokens (GPT-5.2-codex), a naive implementation could cost $5-20/day for an active user. Design the stable prefix structure in Phase 1 and monitor `cached_tokens` in production. Target >80% cache hit rate.

3. **ADB connection drops silently and frequently** — droidrun's `ensure_connected()` only checks an internal flag, not the actual USB connection state. After screen lock, cable wiggle, or host USB power management events, the device goes "offline" with no error propagated. Implement a dedicated ADB health monitor (poll `adb devices` every 30s), automatic reconnection with exponential backoff, and a visible connection status indicator. Guide users to check "Always allow from this computer" during setup. Build this in Phase 2, not Phase 4.

4. **Dating app ban detection is multi-signal and permanent** — Tinder/Bumble/Hinge detect bots via timing patterns, accessibility service presence, Portal APK presence, and behavioral fingerprinting. Match Group's cross-app Identity Graph means a Tinder ban likely triggers simultaneous Hinge and OkCupid bans. StealthDriver is the baseline; additionally implement activity scheduling (waking hours only), minimum response delays proportional to message length, and per-platform rate limits. A ban is unrecoverable — users lose all matches and conversation history.

5. **Accessibility tree parsing is fragile across apps and app updates** — RecyclerView only exposes items currently rendered on screen; off-screen messages are invisible to the accessibility tree. Some apps use Canvas-based rendering with zero accessibility nodes. App Cards must be authored for every target app, maintained per app version, and supplemented with screenshot + vision model fallback when tree parsing fails. Build regression tests that capture accessibility tree snapshots and verify parsing after each app update.

## Implications for Roadmap

The architecture has clear dependency chains that dictate build order. The database and memory layer must exist before any agent can write data. The device agent must produce real message data before the texting agent can be meaningfully tested against real conversation structure. The end-to-end approval loop requires both agents working together. Safety layers and desktop packaging are last because they layer on top of working functionality and add build complexity.

### Phase 0: Pre-Development Validation
**Rationale:** The ChatGPT subscription cost model assumption is architecturally wrong and will invalidate all subsequent planning if not resolved before writing code. This is the highest-risk item in the entire project — it affects user story, economics, and LLM model selection.
**Delivers:** Validated OpenAI API key access approach, confirmed model (GPT-5.3-codex or fallback to GPT-5.2-codex), pricing tier confirmed, updated project constraints reflecting direct API billing, per-user cost estimate
**Addresses pitfall:** ChatGPT subscription misunderstanding (CRITICAL)
**Actions:** Make a direct API call using an OpenAI API key to confirm model access; document actual pricing; design daily token budget targets; update all project docs to remove subscription OAuth references

### Phase 1: Foundation
**Rationale:** Nothing else works without the data layer, auth, and basic project skeleton. Prompt caching architecture must be designed here — it cannot be retrofitted later without rewriting all LLM integration code.
**Delivers:** libSQL database schema + connection layer (messages, persons, posts, drafts, media_refs tables with vector columns), FastAPI skeleton with JWT auth middleware and WebSocket event hub, markdown memory filesystem structure with git init, basic React PWA shell with auth flow, prompt caching design validated with a test LLM call that confirms `cached_tokens > 0`
**Features from FEATURES.md:** Basic JWT authentication, person slug identity tracking, libSQL storage foundation
**Avoids:** LLM cost explosion (design stable prompt prefix before any agent code), JWT security mistakes (random 256-bit secret in OS keychain)
**Research flag:** STANDARD PATTERNS — FastAPI, libSQL, basic JWT, Vite + React are thoroughly documented. Skip research-phase for this phase.

### Phase 2: Device Control Agent
**Rationale:** The device agent is simpler (droidrun provides the core) and produces the data the texting agent consumes. Cannot test the texting agent meaningfully without real extracted messages. ADB health monitoring must be built here — it is foundational to persistent operation, not an afterthought.
**Delivers:** droidrun integration with custom tool set (insert_message, insert_post, insert_media with fixed parameterized INSERTs), App Cards for Tinder + WhatsApp, scroll-and-collect message extraction with deduplication, ADB health monitor with exponential backoff reconnection, connection status indicator in UI, app allowlist enforcement, media extraction to filesystem
**Features from FEATURES.md:** Message reading/extraction via ADB, app allowlist, initial multi-app support (2 apps), basic media extraction
**Avoids:** ADB connection fragility (dedicated health monitor with reconnection), accessibility tree parsing failures (App Cards + scroll-and-collect + vision fallback), dating app ban detection (StealthDriver integration from day one)
**Research flag:** NEEDS DEEPER RESEARCH — droidrun's persistent operation mode (vs. single-task) is novel usage requiring a spike. App Card authoring for each target app requires testing against live apps. Effort estimate for App Card maintenance is unknown and could significantly affect timeline.

### Phase 3: Texting Agent + Memory System
**Rationale:** Depends on Phase 2 producing real message data. Context compaction and memory file management are tightly coupled and must be designed together — implementing one without the other creates a fragile system.
**Delivers:** Per-person LLM thread management (one thread per person via Responses API `previous_response_id`, persisted to DB for restart recovery), cache-optimized prompt prefix construction, per-person markdown memory read/write tools (with path constraints — memory root only, no deletion), draft production pipeline (2-3 options with different tones), context compaction integration with memory re-read after compaction, git auto-commit via gitpython after each agent session
**Features from FEATURES.md:** AI response draft generation, per-person markdown memory (minimum 2 file types), prompt caching architecture, context compaction, initial communication style matching
**Avoids:** Context window exhaustion (compaction threshold configured at 80% of limit), storing conversation state in memory only (persist `previous_response_id` to DB), single LLM thread for all conversations (one thread per person, enforced at orchestrator level), re-reading all memory files on every agent turn (cache in-process, re-read only after compaction or explicit update)
**Research flag:** NEEDS DEEPER RESEARCH — Responses API `previous_response_id` persistence across process restarts and behavior after compaction + memory file re-injection need hands-on validation. Simulate a 500+ message conversation before building the full agent to verify compaction flow.

### Phase 4: End-to-End Flow and UI
**Rationale:** First phase where all components are exercised together. Agent orchestrator ties both agents together. Draft approval UI closes the loop from extracted message to sent response. This phase validates whether the read-draft-approve-send loop actually works end to end.
**Delivers:** Agent orchestrator with DB poll loop and asyncio task lifecycle management for both agents, WebSocket event hub translating agent events to UI-meaningful events (drafts_ready, message_sent, agent_error — never exposing droidrun internals or LLM tokens), draft approval UI (approve as-is / edit then approve / dismiss), conversation list with draft badges and last activity timestamps, device agent send capability via StealthDriver
**Features from FEATURES.md:** Human-in-the-loop approval workflow, chat list PWA UI, message sending via device control
**Avoids:** Direct agent communication (DB-mediated coordination enforced), coupling frontend to agent internals (WebSocket hub as translation layer), dynamic SQL for agent writes (fixed parameterized INSERTs only at DB driver level)
**Research flag:** STANDARD PATTERNS — FastAPI WebSocket hub, Zustand state management, React approval UI patterns are well-documented. Skip research-phase.

### Phase 5: Memory System Depth + Vector Search
**Rationale:** Once the core loop is validated with real conversations, deepen the memory system. Vector search and FTS5 are required when conversations grow beyond the context window — this becomes urgent for any active user within days.
**Delivers:** Full 7-file dossier system per person (all file types), libSQL vector search (F32_BLOB + vector_top_k() + DiskANN indexes with compression) with text-embedding-3-small embeddings stored in a separate table, FTS5 full-text search on messages, user-editable memory UI in the PWA (structured form view with markdown as advanced option), git-backed rollback with commit history visible in UI, watchfiles integration for detecting external memory edits
**Features from FEATURES.md:** Full markdown dossier system, vector + FTS search on messages, user-editable memory UI, git-backed rollback, context compaction refinement
**Avoids:** Memory system bloat (file size validation, stale short_term_facts cleanup), embedding storage performance trap (separate table with FK, not inline with messages), git commit on every write (batch per agent session — one commit per response cycle)
**Research flag:** STANDARD PATTERNS for vector search pattern itself. Note: libSQL DiskANN index creation time on realistic data volumes (10K+ messages) needs empirical testing — index creation can take hours on large tables.

### Phase 6: YOLO Mode + Proper Auth
**Rationale:** YOLO mode is only safe to ship after users have experienced and trusted the manual approval workflow through Phase 4. Proper JWT auth (temp token URL from system tray) is required before moving beyond developer-only usage.
**Delivers:** YOLO mode with confidence gate (user-configurable threshold, default 0.8), separate LLM safety filter call per draft, per-person opt-in (never default on), temp token URL generation from system tray (single-use, 5-minute expiry), full token exchange flow (temp -> refresh + access JWT), IndexedDB token storage in frontend, "what YOLO sent" review screen for first hour of usage
**Features from FEATURES.md:** YOLO mode, proper JWT auth flow
**Avoids:** YOLO mode without confidence gate and safety filter (the "looks done but isn't" checklist item), JWT signed with hardcoded secret, temp token over plain HTTP (even on localhost, use HTTPS with self-signed cert)
**Research flag:** NEEDS DEEPER RESEARCH — Confidence scoring implementation (what features predict a "confident" draft?) requires design work with real conversation data. The safety filter prompt needs iteration before shipping. No well-established pattern to follow here.

### Phase 7: Desktop Packaging and Distribution
**Rationale:** Packaging is expensive development time and should wait until the core product is validated with technical early adopters running from source. This is the "last mile" for non-technical users.
**Delivers:** PyInstaller bundle of Python backend + all dependencies + ADB binaries, Tauri sidecar integration with health check before webview opens, system tray controls (start/stop agents, connection status, open in browser), guided ADB setup wizard for non-technical users (USB driver installation, USB debugging activation, "Always allow" prompt guidance, USB cable quality check), code signing for macOS (notarization) and Windows (Authenticode)
**Features from FEATURES.md:** Desktop app packaging, guided setup wizard, system tray operation, guided ADB setup for non-technical users
**Avoids:** Requiring users to install ADB separately (bundle binaries), showing raw ADB errors in UI (translate to plain English: "Please unlock your phone and tap Allow"), missing code signing (OS "unidentified developer" warnings cause immediate uninstall)
**Research flag:** NEEDS DEEPER RESEARCH — PyInstaller bundling of droidrun + LlamaIndex + native dependencies has known complexity and may require custom hooks. Test on clean Windows, macOS, and Linux installs before committing. `briefcase` (BeeWare) is the documented fallback if PyInstaller fails.

### Phase Ordering Rationale

- Phase 0 is mandatory before any code: the cost model assumption is wrong and will invalidate all subsequent planning if not corrected first.
- Phases 1-2 establish the data spine (DB schema -> device agent extraction) that everything else depends on; neither agent can work without the DB layer.
- Phase 3 depends on Phase 2 producing real messages; testing a texting agent against synthetic data misses the accessibility tree complexity and realistic conversation structure.
- Phase 4 requires both agents functional; end-to-end flow testing cannot happen earlier without both sides of the read-draft-approve-send loop.
- Phase 5 (memory depth) and Phase 6 (YOLO + auth) can be sequenced based on user feedback from early adopters who complete Phase 4 — they are independent of each other.
- Phase 7 (packaging) is intentionally last because it requires everything else to be stable first; packaging a broken system is wasted effort and a poor first impression.

### Research Flags

Phases needing deeper research during planning:
- **Phase 2 (Device Control):** droidrun's persistent operation mode is novel usage of a single-task framework; App Cards need live app testing; App Card maintenance effort per app is unknown and schedule-critical
- **Phase 3 (Texting Agent):** Responses API `previous_response_id` persistence across process restarts and compaction re-injection flow need hands-on spike before building the full agent
- **Phase 6 (YOLO Mode):** Confidence scoring design has no established pattern in the research; needs iteration with real conversation data before implementation
- **Phase 7 (Desktop Packaging):** PyInstaller + droidrun + LlamaIndex bundling is high risk; needs clean-install testing before committing to this approach

Phases with standard patterns (skip research-phase):
- **Phase 1 (Foundation):** FastAPI, libSQL, JWT, Vite + React are all thoroughly documented; patterns are established
- **Phase 4 (End-to-End Flow):** WebSocket hub, Zustand state management, React approval UI are well-understood standard patterns
- **Phase 5 (Memory + Vector Search):** libSQL vector search pattern is documented; the engineering work is substantial but the pattern is clear

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | MEDIUM | Individual packages verified at correct Feb 2026 versions. Novel composition (droidrun + FastAPI + Tauri sidecar + libSQL vector) is untested end-to-end. PyInstaller + droidrun + LlamaIndex bundling needs validation. |
| Features | MEDIUM | Competitor feature landscape is well-documented from multiple sources. The novel combination (device control + deep memory + approval workflow) has no direct precedent to validate against. Feature dependencies are well-mapped. |
| Architecture | MEDIUM-HIGH | Core patterns (DB-mediated coordination, asyncio lifespan tasks, append-only writes, prompt prefix structure) are well-grounded in official docs and source code. OpenAI subscription OAuth access is confirmed invalid and must be replaced. |
| Pitfalls | MEDIUM-HIGH | Critical pitfalls verified against official docs and source code (HIGH confidence). Dating app ban detection mechanisms are inferred from community reports rather than platform documentation (MEDIUM confidence). |

**Overall confidence:** MEDIUM

### Gaps to Address

- **OpenAI API access and cost model (CRITICAL):** The ChatGPT subscription assumption is wrong. Before any development, validate: which model (GPT-5.3-codex vs. GPT-5.2-codex fallback), API pricing, prompt caching effectiveness at expected conversation volume, and whether per-token cost is acceptable to target users (who expected "free via subscription"). At $1.75/1M input tokens with imperfect caching, an active user managing 10 conversations could spend $3-15/day.

- **droidrun persistent operation mode:** droidrun is designed for single-session task completion, not 24/7 continuous monitoring. Wrapping it into a polling loop with ADB health recovery, per-session App Card loading, and graceful state transition handling is novel engineering with no reference implementation. Spike this in Phase 2 before estimating the full phase.

- **App Card authoring effort per app:** Research notes that App Cards are required for each target app, but the effort to author and maintain them across Tinder, Bumble, Hinge, WhatsApp, and Instagram DMs is unknown. This could significantly affect Phase 2 timeline estimates. Each app update can break an App Card.

- **libSQL Python vector search API maturity:** libSQL vector search documentation is primarily TypeScript/JavaScript. The Python API (`libsql` package, v0.1.11) for F32_BLOB columns, `vector_top_k()`, and DiskANN index creation behavior needs hands-on validation. Index creation time on realistic data volumes (10K+ messages) needs empirical testing.

- **PyInstaller + LlamaIndex bundling complexity:** Bundling LlamaIndex with all its transitive ML dependencies via PyInstaller has known complexity and often requires custom hooks or spec file configuration. The fallback to `briefcase` (BeeWare) is documented but has its own limitations. Test this before Phase 7 is planned in detail.

- **GPT-5.3-codex API pricing:** Model was rolling out in the weeks following the research date. Pricing had not been officially published. Use GPT-5.2-codex pricing ($1.75/1M input, $14.00/1M output) as the planning baseline.

## Sources

### Primary (HIGH confidence)
- droidrun v5 source code and documentation (local: `references/droidrun/`) — device agent capabilities, StealthDriver implementation, App Cards system, Portal APK, AndroidDriver + StateProvider connection handling
- OpenAI Responses API reference — `previous_response_id`, `/responses/compact`, prompt caching mechanics, `prompt_cache_retention`
- OpenAI Prompt Caching Guide and Cookbook — prefix structure requirements, 1024+ token threshold, 5-60 minute eviction window, cache hit monitoring
- OpenAI Apps SDK Authentication docs — confirmed that subscription billing and API billing are entirely separate systems
- FastAPI official docs — WebSocket, background tasks, lifespan context
- Tauri v2 Sidecar documentation — sidecar spawn pattern, capabilities config, sidecar IPC
- Android ADB documentation — connection state machine, USB authorization behavior, adb devices output parsing
- Turso libSQL vector search docs — F32_BLOB columns, `vector_top_k()`, DiskANN compression parameters
- arXiv 2512.12686 (Memoria) — academic validation of dual-memory architecture; 38.7% reduction in inference time vs. full-context prompting
- arXiv 2504.19413 (Mem0) — production memory system design patterns for AI agents

### Secondary (MEDIUM confidence)
- Competitor analysis: YourMove AI, Winggg, CupidBot, FireTexts, OxMarco/AI-dating-helper — feature landscape and competitive positioning gaps
- Tauri v2 + Python FastAPI sidecar community example (github.com/dieharders) — integration pattern validation
- libSQL space complexity blog post (turso.tech) — vector index storage overhead: reported 3.5MB -> 50MB growth on large tables
- Dating app anti-bot detection community reports — ban signals, timing patterns, Match Group Identity Graph cross-app banning
- Norton 2025 survey — 60% of daters report detecting AI-written conversations (market context for privacy positioning)
- Microsoft AI Agent Orchestration Patterns — general agent coordination design patterns
- Human-in-the-loop workflow standards (Zapier, LangChain docs) — approve/edit/reject implementation patterns
- OpenAI community forum moderator responses — confirming subscription OAuth is not possible for third-party apps

### Tertiary (LOW confidence)
- GitPython maintenance status — project is in maintenance mode but stable; subprocess git calls are a documented fallback if needed
- Community reports on PyInstaller + LlamaIndex bundling complexity — needs direct testing to confirm impact
- GPT-5.3-codex API pricing estimates — model was rolling out at time of research; pricing not yet finalized by OpenAI
- Persistent markdown memory pattern for AI assistants (single blog source) — corroborated by arXiv papers but thin community implementation evidence

---
*Research completed: 2026-02-22*
*Ready for roadmap: yes*
