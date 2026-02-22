# Technology Stack

**Analysis Date:** 2026-02-22

> NOTE: This codebase is pre-implementation. The stack below is derived from
> `docs/ROUGH_IDEA_20260222.md`. No source files exist yet. All entries
> represent the intended/planned stack as documented by the project author.

## Languages

**Primary:**
- Python - Backend server, device control agent, pydantic-ai agent orchestration
- TypeScript/JavaScript - Frontend PWA (Vite + React)
- Go or Rust (TBD) - Potential rewrite of the Python backend into a single distributable binary (see `docs/ROUGH_IDEA_20260222.md` line 5)

**Secondary:**
- SQL - SQLite / libSQL queries for message/memory storage
- Markdown - Human memory files stored as plain `.md` files in a git-tracked memory directory

## Runtime

**Environment:**
- Python (uv preferred per environment config) - Backend
- Node.js (via nvm) - Frontend build toolchain
- Go toolchain / Rust toolchain - Available if backend rewrite proceeds

**Package Manager:**
- Python: `uv`
- Node: `npm` or compatible (driven by Vite scaffold)
- Lockfile: Not yet present

## Frameworks

**Core:**
- FastAPI - Python HTTP server exposing REST API for frontend and agent coordination
- droidrun - Android device control via ADB; modified to emulate human behavior (not just testing)
- pydantic-ai - Python AI agent framework wrapping OpenAI API calls with structured outputs and tool use
- Vite - Frontend build toolchain / dev server
- React (implied by Vite + shadcn/ui) - Frontend UI framework

**UI:**
- shadcn/ui - Component library (Radix UI primitives + Tailwind CSS)
- Tailwind CSS - Utility CSS (required by shadcn/ui)

**State Management:**
- Zustand - Client-side state management in the frontend PWA

**Testing:**
- Not yet specified

**Build/Dev:**
- Vite - Frontend dev server and production build
- PWA plugin (Vite) - Service worker / offline capability

## Key Dependencies

**Critical:**
- `droidrun` (Python) - Core Android automation; source reference for Go/Rust rewrite
- `pydantic-ai` (Python) - Agent orchestration layer wrapping OpenAI responses API
- `openai` (Python) - OpenAI API client; used for GPT model access via OAuth subscription
- `fastapi` (Python) - REST API server
- `uvicorn` (Python) - ASGI server for FastAPI
- `libsql-client` or compatible (Python) - Vector-enabled SQLite (libSQL/Turso) client

**Infrastructure:**
- `libsql` / Turso-compatible SQLite - Centralized DB with vector search support; stores messages, posts, conversation metadata, person slugs
- `sqlite` - Local SQLite DB (may be same libSQL instance running locally)
- Git (subprocess) - Memory directory versioning; agents have limited git tooling (add + commit only)

**Frontend:**
- `zustand` - State management
- `shadcn/ui` + `@radix-ui/*` - UI components
- `tailwindcss` - CSS framework

## Configuration

**Environment:**
- Backend requires environment variables for: OpenAI API credentials / OAuth token, ADB device configuration, JWT secret for frontend auth token, memory root directory path, libSQL database path/URL
- `.env` file expected (not yet present)
- JWT-signed auth token required before frontend can access backend API

**Build:**
- No build config files present yet
- Frontend: `vite.config.ts` (planned)
- Backend: `pyproject.toml` (planned, using `uv`)

## Platform Requirements

**Development:**
- Linux / macOS host with ADB installed or bundled
- Android device connected via USB or Wi-Fi ADB
- Node.js (nvm), Python (uv), Go or Rust toolchain

**Production:**
- Self-contained distributable package including ADB binaries
- Backend runs as localhost server; frontend served as PWA accessed via browser
- Auth flow generates a ready-to-open URL with embedded JWT token for the user

---

*Stack analysis: 2026-02-22 — pre-implementation, derived from docs/ROUGH_IDEA_20260222.md*
