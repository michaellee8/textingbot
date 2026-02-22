# Codebase Structure

**Analysis Date:** 2026-02-22

## Current State

This repository is in the **pre-implementation phase**. No application source code has been written yet. The structure below describes what currently exists (the GSD development tooling and a design document) plus the planned directory layout for the application to be built.

---

## Current Directory Layout

```
textingbot/
├── .claude/                    # GSD AI workflow tooling (installed, operational)
│   ├── agents/                 # Sub-agent definitions for GSD commands
│   ├── commands/
│   │   └── gsd/               # Slash command definitions (/gsd:*)
│   ├── get-shit-done/         # GSD workflow engine
│   │   ├── bin/               # Compiled CJS tool binary
│   │   ├── references/        # GSD reference documents (principles, patterns)
│   │   ├── templates/         # Document templates for .planning/ files
│   │   │   └── codebase/      # Codebase map templates (STACK, ARCH, etc.)
│   │   └── workflows/         # Workflow definitions for each GSD command
│   ├── hooks/                 # Claude Code session hooks
│   ├── skills/                # Optional skill modules
│   │   └── external-subagents/ # Multi-agent delegation skill
│   ├── gsd-file-manifest.json # GSD file integrity manifest
│   ├── package.json           # CJS module declaration
│   ├── settings.json          # Claude Code settings (sandbox, hooks, statusline)
│   └── settings.local.json    # Local overrides (gitignored)
├── .planning/                 # GSD planning artifacts
│   └── codebase/              # Codebase analysis documents (this directory)
├── docs/                      # Project documentation
│   └── ROUGH_IDEA_20260222.md # Original product spec / design brief
└── .gitignore                 # Ignores settings.local.json, .DS_Store
```

---

## Planned Application Directory Layout

Based on `docs/ROUGH_IDEA_20260222.md`, the following structure is expected when implementation begins:

```
textingbot/
├── backend/                   # Python or Go/Rust server process
│   ├── main.py / main.go      # Server entry point (FastAPI or HTTP)
│   ├── agents/                # Device control agent + texting agent
│   ├── db/                    # Database schema, migrations, query helpers
│   └── ...
├── frontend/                  # Vite PWA frontend
│   ├── src/
│   │   ├── components/        # shadcn/ui based components
│   │   ├── store/             # Zustand state stores
│   │   └── main.ts            # Frontend entry point
│   ├── index.html
│   └── vite.config.ts
├── memory/                    # Markdown memory root (or user-configurable path)
│   ├── me/                    # User's own memory files
│   └── {person-slug}/         # Per-contact memory files
├── data/                      # Database files (libsql)
├── .claude/                   # GSD tooling (already present)
├── .planning/                 # GSD planning artifacts (already present)
└── docs/                      # Documentation (already present)
```

---

## Current Directory Purposes

**.claude/:**
- Purpose: GSD AI workflow system — orchestrates Claude Code for planning, coding, verification
- Contains: Slash commands, workflow definitions, agent specs, compiled tool binary, hooks
- Key files:
  - `.claude/get-shit-done/bin/gsd-tools.cjs` — core GSD state machine (~190KB compiled)
  - `.claude/get-shit-done/bin/gsd-tools.test.cjs` — GSD test suite (~85KB)
  - `.claude/settings.json` — Claude Code session configuration
  - `.claude/gsd-file-manifest.json` — file integrity/version manifest (GSD v1.20.5)
- Committed: Yes (entire `.claude/` except `settings.local.json`)

**.claude/agents/:**
- Purpose: Sub-agent persona definitions consumed by Claude Code Task tool
- Contains: `gsd-codebase-mapper.md`, `gsd-executor.md`, `gsd-planner.md`, `gsd-verifier.md`, etc.
- Naming: `gsd-{role}.md`

**.claude/commands/gsd/:**
- Purpose: Slash command entry points invoked by user as `/gsd:<command>`
- Contains: One `.md` file per command (`execute-phase.md`, `plan-phase.md`, `map-codebase.md`, etc.)
- Naming: `{command-name}.md` (kebab-case)

**.claude/get-shit-done/workflows/:**
- Purpose: Step-by-step workflow definitions implementing GSD command logic
- Contains: Detailed procedural documents referenced by commands
- Naming: `{workflow-name}.md` (mirrors command names)

**.claude/get-shit-done/templates/:**
- Purpose: Document templates used to create `.planning/` files
- Contains: Templates for project.md, milestone.md, phase docs, codebase analysis docs
- Subdirectory `codebase/`: Templates for STACK.md, ARCHITECTURE.md, STRUCTURE.md, CONVENTIONS.md, TESTING.md, INTEGRATIONS.md, CONCERNS.md

**.claude/get-shit-done/references/:**
- Purpose: Authoritative reference documents on GSD patterns, principles, and configuration
- Contains: `planning-config.md`, `verification-patterns.md`, `tdd.md`, `git-integration.md`, `model-profiles.md`, etc.

**.claude/hooks/:**
- Purpose: Claude Code lifecycle hooks
- Contains:
  - `gsd-check-update.js` — checks npm for GSD updates on session start (background, non-blocking)
  - `gsd-statusline.js` — renders statusline showing model, active task, context window usage

**.claude/skills/external-subagents/:**
- Purpose: Optional skill teaching agents to delegate tasks to other AI CLIs (Claude Code, Codex, Gemini)
- Contains: `SKILL.md`, `references/` with per-CLI flag documentation

**.planning/codebase/:**
- Purpose: Codebase analysis documents written by GSD mapper agents
- Contains: ARCHITECTURE.md, STRUCTURE.md (and eventually STACK.md, CONVENTIONS.md, TESTING.md, INTEGRATIONS.md, CONCERNS.md)
- Committed: Yes

**docs/:**
- Purpose: Product documentation and design briefs
- Contains: `ROUGH_IDEA_20260222.md` — original product specification
- Committed: Yes

---

## Key File Locations

**Planning & Design:**
- `docs/ROUGH_IDEA_20260222.md` — complete product spec (read this first when starting implementation)
- `.planning/codebase/ARCHITECTURE.md` — this repo's architecture analysis

**GSD Tooling Entry Points:**
- `.claude/commands/gsd/execute-phase.md` — execute a planned development phase
- `.claude/commands/gsd/plan-phase.md` — plan a new implementation phase
- `.claude/commands/gsd/map-codebase.md` — run codebase analysis

**GSD Core:**
- `.claude/get-shit-done/bin/gsd-tools.cjs` — compiled state management binary
- `.claude/get-shit-done/VERSION` — GSD version file (`1.20.5`)
- `.claude/gsd-file-manifest.json` — all tracked GSD file hashes

**Configuration:**
- `.claude/settings.json` — Claude Code session/sandbox/hook settings
- `.claude/settings.local.json` — local sandbox overrides (gitignored)
- `.gitignore` — ignores `.claude/settings.local.json` and `.DS_Store`

---

## Naming Conventions

**Files (existing .claude tooling):**
- `kebab-case.md` — all workflow, command, template, and reference documents
- `gsd-{role}.md` — agent definition files
- `gsd-{name}.js` — hook scripts
- `UPPERCASE.md` — top-level important docs (ROUGH_IDEA, ARCHITECTURE, STRUCTURE, etc.)

**Directories:**
- `kebab-case` — all directories (get-shit-done, external-subagents)
- Plural for collections: `agents/`, `commands/`, `templates/`, `workflows/`, `references/`, `hooks/`, `skills/`

**Memory system (planned):**
- Person slug: `{name}-{digits}` e.g. `henry-1234`, `candy-5567`; `me` for the user
- Memory files: `important_facts.md`, `short_term_facts.md`, `personality.md`, etc. (snake_case)
- Media files: `{date}-{time}-{short-description}` e.g. `20260222-1430-coffee-photo`

---

## Where to Add New Code

**Backend server (when starting implementation):**
- Primary code: `backend/` (create this directory)
- Entry point: `backend/main.py` (Python/FastAPI) or `backend/main.go` (Go)
- Agent code: `backend/agents/`
- Database layer: `backend/db/`

**Frontend (when starting implementation):**
- Primary code: `frontend/src/`
- Components: `frontend/src/components/`
- State: `frontend/src/store/`
- Entry: `frontend/src/main.ts`

**New GSD slash command:**
- Definition: `.claude/commands/gsd/{command-name}.md`
- Workflow logic: `.claude/get-shit-done/workflows/{command-name}.md`

**New GSD agent:**
- Definition: `.claude/agents/gsd-{role}.md`

**New GSD template:**
- Implementation: `.claude/get-shit-done/templates/{name}.md`
- Codebase templates: `.claude/get-shit-done/templates/codebase/{NAME}.md`

**Planning documents:**
- All GSD-generated planning files: `.planning/`
- Codebase analysis: `.planning/codebase/`

---

## Special Directories

**.claude/:**
- Purpose: GSD workflow tooling — NOT application code
- Generated: No (source of truth; managed by `npx get-shit-done-cc`)
- Committed: Yes (except `settings.local.json`)
- Update: Run `/gsd:update` or `npx get-shit-done-cc` to upgrade GSD

**.planning/:**
- Purpose: Living planning documents generated and maintained by GSD commands
- Generated: Partially (GSD creates initial files; human/agent edits them)
- Committed: Yes (planning docs are version-controlled)

**memory/ (planned):**
- Purpose: Per-person markdown memory files
- Generated: By Texting Agent
- Committed: Yes (treated as its own git repo for rollback capability)
- Note: `medias/` subdirectories are gitignored; media files are agent-add-only

---

*Structure analysis: 2026-02-22*
*Update when application directories are created or directory structure changes*
