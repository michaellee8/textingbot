# Stack Research

**Domain:** Autonomous Android texting bot with AI conversation management
**Researched:** 2026-02-22
**Confidence:** MEDIUM (novel integration pattern; individual components verified, composition untested)

## Recommended Stack

### Backend Core

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Python | 3.12 | Runtime | DroidRun requires >=3.11,<3.14. 3.12 is mature and well-tested with all dependencies. Avoid 3.13 unless droidrun explicitly certifies it. |
| FastAPI | ~0.129.x | HTTP API server | Async-native, Pydantic v2 integration, WebSocket support for live updates, de facto standard for Python APIs. The project needs SSE/WebSocket for real-time draft notifications. |
| uvicorn | latest | ASGI server | Standard production server for FastAPI. Use with `--workers 1` since this is a local desktop app, not a scaled service. |
| droidrun | 0.5.0.dev6 (pinned) | Android device control | The foundation of the device control agent. Uses LlamaIndex 0.14.x + async_adbutils for ADB communication. Must be vendored/pinned -- it is pre-1.0 and breaking changes are expected. |
| OpenAI Python SDK | ~2.21.x | LLM API client | Official SDK for Responses API, prompt caching, and `/responses/compact` endpoint. Use this directly for the texting agent (NOT through LlamaIndex). |
| Pydantic | >=2.11 | Data validation | Already a dependency of both FastAPI and droidrun. Use for all data models, API schemas, and config. |
| PyJWT | >=2.8 | JWT authentication | Lightweight JWT signing/verification. FastAPI's security utilities work with PyJWT directly. No need for heavier auth libraries for a local-only app. |

### Database

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| libSQL (via `libsql` package) | 0.1.11+ | Messages, posts, embeddings, person-slug mappings | SQLite-compatible with native vector search (F32_BLOB columns + `vector_top_k()`). Single file DB, no external service. Full-text search via FTS5. Append-only writes for agents, read transactions for queries. |
| sqlalchemy-libsql | 0.1.x | SQLAlchemy dialect (optional) | Only if you want ORM access. For this project, raw SQL via the `libsql` package is simpler and gives direct control over vector operations and read transactions. Recommend raw SQL. |

**Important:** The `libsql-client` and `libsql-experimental` packages are **deprecated** as of June 2025. Use the `libsql` package instead.

### AI / LLM

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| OpenAI Responses API | current | Texting agent LLM interface | `previous_response_id` for conversation chaining, automatic prompt caching (40-80% cost reduction), `/responses/compact` for context management. This is the correct API for long-running conversation threads -- NOT Chat Completions. |
| text-embedding-3-small | current | Vector embeddings for messages/posts | 1536 dimensions (or reduced to 512 for storage efficiency). Low cost. Used to generate embeddings for libSQL vector search. |
| LlamaIndex | 0.14.4 (pinned) | DroidRun's agent framework | Pinned by droidrun. Do NOT upgrade independently -- droidrun pins exact versions. Only used for the device control agent. The texting agent should use OpenAI SDK directly. |

### Frontend

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| React | 19.2.x | UI framework | Latest stable. Server components not needed (SPA/PWA), but React 19's improvements to Suspense and transitions benefit the chat UI. |
| Vite | 6.x (LTS) or 7.x | Build tool / dev server | Vite 7 is latest but 6.4 still receives backports. Use Vite 6 for stability or Vite 7 if starting fresh. Fast HMR, native ESM, simple config. |
| TypeScript | 5.x | Type safety | Non-negotiable for a project with complex state management and API contracts. |
| shadcn/ui | latest (Feb 2026) | Component library | Not an npm package -- it's a code-generation CLI. Components are copied into your project, fully customizable. Built on Radix UI (use unified `radix-ui` package as of Feb 2026). Supports Vite + React. |
| Zustand | 5.0.x | State management | Under 1KB gzipped. Hook-based, no Provider wrapper, no boilerplate. Perfect for managing conversation list state, draft queue, and settings. Preferred over Redux for this scale. |
| TanStack Query | 5.x | Server state / API caching | Manages API request lifecycle (loading, error, refetching). Use for all FastAPI data fetching. Zustand for client state, TanStack Query for server state. |
| Tailwind CSS | 4.x | Styling | Required by shadcn/ui. Utility-first CSS with design tokens. |

### Desktop Wrapper

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| Tauri | 2.10.x | Desktop app shell | 10x smaller than Electron (~10MB vs ~100MB+), 30-40MB RAM vs 250MB+. Native system tray support. Sidecar support for bundling Python backend as PyInstaller executable. Uses system webview (no bundled Chromium). |
| PyInstaller | 6.19.x | Python backend packaging | Bundles Python + all dependencies + ADB binaries into single executable. Tauri launches this as a sidecar process. Cross-platform but must build per-platform. |

### Supporting Libraries (Python)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| async_adbutils | 0.1.0 | Async ADB communication | Comes as droidrun dependency. Do not install separately. |
| GitPython | 3.1.x | Git operations for memory backup | Stage + commit markdown memory changes. Limit exposed operations to add/commit only (agent safety). Note: project is in maintenance mode but stable. |
| aiofiles | >=25.1.0 | Async file I/O | Read/write markdown memory files without blocking the event loop. Already a droidrun dependency. |
| httpx | >=0.27 | Async HTTP client | For OpenAI API calls and any HTTP needs. Already a droidrun dependency. Prefer over `requests` for async. |
| python-dotenv | >=1.2 | Environment config | Local config loading. Already a droidrun dependency. |
| watchfiles | latest | File system watching | Watch markdown memory directory for external edits (user editing via UI or text editor). Trigger re-read events. |

### Supporting Libraries (Frontend)

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| @tauri-apps/api | 2.x | Tauri IPC | Communication between frontend and Tauri shell (system tray, window management, sidecar lifecycle). |
| react-router | 7.x | Client-side routing | PWA navigation between chat list, conversation detail, settings, memory editor. |
| lucide-react | latest | Icons | Default icon set for shadcn/ui. |
| sonner | latest | Toast notifications | Notifications for new messages, draft ready, send confirmations. Integrates with shadcn/ui. |
| @tanstack/react-virtual | latest | Virtual scrolling | For long message lists and conversation history. Critical for performance with large chat histories. |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| uv | Python package manager | Fast, reliable Python package management. Use instead of pip/poetry. DroidRun already uses uv (uv.lock in repo). |
| ruff | Python linting + formatting | Replaces black + flake8 + isort. Already configured in droidrun. Use same config. |
| mypy | Type checking | Static type verification for Python backend. |
| Biome or ESLint + Prettier | Frontend linting/formatting | Biome is faster (Rust-based). ESLint if you need plugin ecosystem. |
| Vitest | Frontend testing | Vite-native test runner. Drop-in replacement for Jest with better Vite integration. |
| pytest + pytest-asyncio | Backend testing | Standard Python testing. pytest-asyncio for async FastAPI endpoint tests. |

## Installation

### Backend (Python)

```bash
# Create project with uv
uv init textingbot-backend
cd textingbot-backend

# Core dependencies
uv add fastapi uvicorn[standard] pydantic pyjwt httpx aiofiles python-dotenv

# Database
uv add libsql

# LLM
uv add openai

# Device control (pin exact version)
uv add "droidrun==0.5.0.dev6"

# Memory system
uv add gitpython watchfiles

# Dev dependencies
uv add --dev ruff mypy pytest pytest-asyncio

# Packaging
uv add --dev pyinstaller
```

### Frontend

```bash
# Scaffold project
npm create vite@latest textingbot-ui -- --template react-ts

cd textingbot-ui

# Core
npm install zustand @tanstack/react-query react-router

# UI
npx shadcn@latest init
npm install tailwindcss @tailwindcss/vite

# Desktop integration
npm install @tauri-apps/api @tauri-apps/cli

# Supporting
npm install lucide-react sonner @tanstack/react-virtual

# Dev
npm install -D vitest @testing-library/react typescript
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Tauri 2.x | Electron | If you need full Node.js ecosystem, advanced multi-window workflows, or WebRTC. Electron is safer for complex desktop features but 10x heavier. For a system tray + single window + sidecar pattern, Tauri wins. |
| Zustand 5.x | Redux Toolkit | If the app grows to require complex middleware chains, time-travel debugging, or you have a team already proficient in Redux. Overkill for this project's scope. |
| libSQL (raw SQL) | SQLAlchemy + sqlalchemy-libsql | If you want ORM abstractions for complex queries. For this project, raw SQL is better because vector search (`vector_top_k()`) and FTS5 require direct SQL, and the append-only insert pattern is simple enough without an ORM. |
| OpenAI Responses API (direct) | LlamaIndex for texting agent | If you need to swap LLM providers. PROJECT.md explicitly says GPT-5.3-codex only, and LlamaIndex adds overhead without benefit for a single-provider texting agent. LlamaIndex stays for droidrun's device agent only. |
| PyInstaller | Nuitka | If you need better performance from compiled Python. Nuitka produces faster executables but has more complex build process. PyInstaller is simpler and well-documented for Tauri sidecar pattern. |
| GitPython | subprocess git calls | If GitPython's maintenance mode becomes a blocker. Direct subprocess calls to git are more reliable long-term but require more error handling code. GitPython is fine for the limited operations needed (add, commit). |
| React 19 | Vue 3 or Svelte 5 | If the developer is more comfortable with Vue/Svelte. shadcn/ui is React-first (Vue port exists but lags). The ecosystem constraint of shadcn/ui makes React the pragmatic choice. |
| TanStack Query | SWR | If you want simpler API. SWR has fewer features (no mutation tracking, no query invalidation patterns). TanStack Query is more capable for the polling + optimistic updates this app needs. |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| `libsql-client` (Python) | Deprecated as of June 2025. Replaced by the `libsql` package. | `libsql` (pip install libsql) |
| `libsql-experimental` | Also deprecated. Was a transitional package. | `libsql` |
| Chat Completions API | OpenAI is sunsetting Assistants API in favor of Responses API. Chat Completions lacks `previous_response_id`, built-in prompt caching optimization, and `/compact` endpoint. | OpenAI Responses API |
| PydanticAI | The rough idea doc mentioned it, but droidrun already uses LlamaIndex. Adding a second agent framework creates unnecessary complexity. The texting agent should use OpenAI SDK directly. | OpenAI Python SDK for texting agent, LlamaIndex (via droidrun) for device agent |
| Electron | 100MB+ bundle size, 250MB+ RAM for a system tray app. The project targets non-technical users who may have modest hardware. | Tauri 2.x |
| Redux / MobX | Unnecessary complexity for a PWA with ~10 pieces of global state. | Zustand |
| Next.js / Remix | SSR frameworks are pointless for a localhost PWA. They add complexity (server components, hydration, routing opinions) without benefit when you're already serving from a local Python backend. | Vite (SPA) |
| ChromaDB / Pinecone / Qdrant | External vector DB services are overkill. The project is local-only, single-user. libSQL's native vector search handles this with zero additional infrastructure. | libSQL with F32_BLOB + vector_top_k() |
| SQLite (standard) | No native vector search. Would require sqlite-vec extension which is less integrated than libSQL's native support. | libSQL |
| python-jose | Deprecated/unmaintained JWT library often referenced in old FastAPI tutorials. | PyJWT |

## Stack Patterns by Variant

**If the ChatGPT subscription OAuth integration proves infeasible:**
- Fall back to standard OpenAI API key authentication
- Remove OAuth flow complexity from auth system
- User enters API key in settings, stored encrypted locally
- This is lower risk but higher cost (pay-per-token vs subscription)

**If PyInstaller bundling has issues with droidrun + LlamaIndex:**
- Use `briefcase` (BeeWare) as alternative Python packager
- Or ship Python separately with an installer script (less elegant but more reliable)
- Tauri sidecar can point to any executable, so the packaging tool is swappable

**If Tauri sidecar IPC proves unreliable:**
- Tauri spawns the Python backend as a subprocess
- Frontend communicates with Python backend over HTTP (localhost:PORT)
- Tauri only handles system tray, window chrome, and process lifecycle
- This is actually the recommended pattern -- Tauri does NOT need to proxy API calls

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| droidrun 0.5.0.dev6 | Python 3.11-3.13, LlamaIndex 0.14.4 | droidrun pins LlamaIndex exactly. Do not upgrade LlamaIndex independently. |
| droidrun 0.5.0.dev6 | llama-index-llms-openai >=0.5.6 | droidrun's OpenAI LLM integration. Only used by device agent. |
| FastAPI ~0.129.x | Pydantic >=2.0, Starlette >=0.40 | FastAPI and droidrun both use Pydantic v2. No conflicts. |
| Tauri 2.10.x | React 19.x, Vite 6.x/7.x | Tauri's frontend is framework-agnostic. Any Vite-based SPA works. |
| shadcn/ui (Feb 2026) | React 19.x, Tailwind 4.x, radix-ui (unified) | Use `radix-ui` unified package, not individual `@radix-ui/react-*` packages. |
| Zustand 5.x | React 18+ | Full React 19 compatibility confirmed. |
| libsql 0.1.11 | Python 3.8+ | Compatible with project's Python 3.12 target. |
| OpenAI SDK 2.21.x | Python 3.9+ | Compatible. Provides Responses API client. |

## Critical Integration Notes

### Two-Agent Architecture: Different LLM Clients

The device control agent and texting agent use **different LLM integration patterns**:

1. **Device Control Agent** (droidrun): Uses LlamaIndex 0.14.x internally. Configure via droidrun's config system. Do not modify LlamaIndex directly.

2. **Texting Agent** (custom): Uses OpenAI Python SDK directly. Responses API with `previous_response_id` for conversation threading. `/responses/compact` for context management. This agent does NOT go through LlamaIndex.

This separation is intentional. LlamaIndex is an implementation detail of droidrun. The texting agent needs direct control over the Responses API for prompt caching and compaction.

### Prompt Caching Architecture

OpenAI's automatic prompt caching works on exact prefix matches of 1024+ tokens. Architecture implications:

- System instructions (stable) go first in every request
- Per-person memory files (semi-stable) go second
- Recent messages (volatile) go last
- This ordering maximizes cache hit rate

The Responses API's `previous_response_id` chaining further improves caching by preserving the entire conversation state server-side.

### libSQL Vector Search Pattern

```sql
-- Create table with vector column
CREATE TABLE messages (
  id INTEGER PRIMARY KEY,
  person_slug TEXT NOT NULL,
  content TEXT NOT NULL,
  embedding F32_BLOB(1536),
  timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- Create vector index
CREATE INDEX messages_vec_idx ON messages (
  libsql_vector_idx(embedding)
);

-- Search for similar messages
SELECT m.content, m.timestamp
FROM vector_top_k('messages_vec_idx', :query_embedding, 10) AS v
JOIN messages m ON m.rowid = v.id
WHERE m.person_slug = :person_slug;
```

### Tauri + Python Sidecar Pattern

```
[Tauri App]
  |
  |-- [System Tray] (Rust/Tauri native)
  |-- [WebView] (React PWA)
  |     |
  |     |-- HTTP requests --> [FastAPI Backend] (Python, port 8741)
  |
  |-- [Sidecar Process Manager]
        |
        |-- Spawns: textingbot-backend (PyInstaller binary)
        |-- Monitors: health check endpoint
        |-- Handles: start/stop/restart lifecycle
```

## Sources

- [FastAPI PyPI](https://pypi.org/project/fastapi/) -- version 0.129.x confirmed, Feb 2026
- [FastAPI Release Notes](https://fastapi.tiangolo.com/release-notes/) -- Python 3.9+ support, Starlette >=0.40
- [libSQL - Turso Docs](https://docs.turso.tech/libsql) -- vector search documentation
- [Turso Native Vector Search](https://turso.tech/vector) -- F32_BLOB, vector_top_k(), DiskANN
- [libsql PyPI](https://pypi.org/project/libsql/) -- v0.1.11, replacement for deprecated libsql-client
- [Tauri 2.0 Sidecar Docs](https://v2.tauri.app/develop/sidecar/) -- external binary embedding
- [Tauri v2 Python Sidecar Example](https://github.com/dieharders/example-tauri-v2-python-server-sidecar) -- reference implementation
- [Tauri System Tray Docs](https://v2.tauri.app/learn/system-tray/) -- system tray API
- [OpenAI Responses API Reference](https://platform.openai.com/docs/api-reference/responses) -- compact endpoint, previous_response_id
- [OpenAI Prompt Caching Guide](https://platform.openai.com/docs/guides/prompt-caching) -- prefix matching, 1024+ token threshold
- [OpenAI Responses Compact](https://platform.openai.com/docs/api-reference/responses/compact) -- context compaction endpoint
- [OpenAI Python SDK Releases](https://github.com/openai/openai-python/releases) -- v2.21.x confirmed
- [shadcn/ui Changelog](https://ui.shadcn.com/docs/changelog) -- Feb 2026 unified radix-ui package
- [Zustand npm](https://www.npmjs.com/package/zustand) -- v5.0.11 confirmed
- [React npm](https://www.npmjs.com/package/react) -- v19.2.4 confirmed
- [TanStack React Query](https://www.npmjs.com/package/@tanstack/react-query) -- v5.90.x confirmed
- [Vite Releases](https://vite.dev/releases) -- v6.x LTS / v7.x latest
- [DroidRun GitHub](https://github.com/droidrun/droidrun) -- v0.5.0.dev6, MIT license
- [DroidRun pyproject.toml](local reference) -- dependency pinning, Python 3.11-3.13
- [OpenAI Apps SDK Auth](https://developers.openai.com/apps-sdk/build/auth/) -- OAuth 2.1 flow documentation
- [PyInstaller PyPI](https://pypi.org/project/pyinstaller/) -- v6.19.0, Python 3.8-3.14
- [GitPython PyPI](https://pypi.org/project/GitPython/) -- v3.1.46, maintenance mode but stable

---
*Stack research for: Autonomous Android texting bot with AI conversation management*
*Researched: 2026-02-22*
