# Codebase Concerns

**Analysis Date:** 2026-02-22

---

> **Note:** This project has no application source code yet. The repository contains only:
> 1. A rough idea document (`docs/ROUGH_IDEA_20260222.md`) describing the planned system
> 2. The GSD planning framework (`.claude/` tooling)
>
> Concerns below cover two domains: (A) risks identified from the idea document before any code exists, and (B) technical debt and fragility in the GSD framework tooling itself — which is the only code present and will be actively used to build the application.

---

## Part A — Pre-Implementation Risks (Idea → Code)

### High-Risk Architectural Decisions

**Android control via ADB/droidrun:**
- Risk: The plan relies on droidrun for Android UI automation. droidrun is described in the idea as "more for testing than bots" — it was not designed for persistent background operation or human-behavior emulation
- Files: `docs/ROUGH_IDEA_20260222.md` (line 2)
- Impact: The entire device-control layer may be fundamentally brittle. Automation detection by dating apps could ban accounts. Screen layouts change with app updates, breaking selectors
- Recommendations: Research droidrun's stability for long-running processes before committing to it. Consider alternative: Accessibility Service on a rooted device or a forked droidrun with bot-behavior patches. The idea already floats a Go/Rust rewrite — this should be evaluated early

**OpenAI OAuth via ChatGPT subscription:**
- Risk: The plan assumes users can auth via ChatGPT subscription to use GPT-5.3-codex through the API. This is not a publicly documented, stable mechanism. OpenAI has changed subscription/API boundaries multiple times
- Files: `docs/ROUGH_IDEA_20260222.md` (line 7)
- Impact: If OpenAI closes this access path or changes pricing, the entire LLM integration must be rebuilt. Locking to one provider with no fallback is a single point of failure
- Recommendations: Implement provider abstraction from the start even if only one provider is used initially. Treat the auth mechanism as unvalidated until confirmed via prototype

**libsql vector extension availability:**
- Risk: The plan calls for a "centralized libsql vector-enabled db." libsql's vector extension support varies by deployment mode (embedded vs. server vs. Turso cloud)
- Files: `docs/ROUGH_IDEA_20260222.md` (line 13)
- Impact: Hybrid full-text + vector search is a core memory feature. If the vector extension is unavailable in the target local-first deployment scenario, the memory architecture collapses
- Recommendations: Prototype the libsql vector extension in a local-only mode before designing the memory system around it. Consider SQLite + sqlite-vec as a fallback

---

## Part B — GSD Framework Code Concerns

### Tech Debt

**Single 5,324-line monolithic CLI tool:**
- Issue: All framework logic — state management, phase operations, roadmap parsing, commit operations, template generation, web search, milestone archiving, scaffold generation, and compound init commands — lives in one file
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs`
- Impact: Finding and modifying behavior requires navigating thousands of lines. Adding new commands risks unintended side effects on unrelated commands. Test coverage verifies external behavior but cannot isolate internal function correctness
- Fix approach: Extract logical groups into modules (e.g., `state.cjs`, `roadmap.cjs`, `phase-ops.cjs`, `git.cjs`) and require them from a thin router file

**Custom YAML frontmatter parser instead of a library:**
- Issue: `extractFrontmatter()` at line 251 and `reconstructFrontmatter()` at line 326 are hand-rolled YAML parsers. They handle only a narrow subset of YAML: string values, simple arrays, two-level nesting. Multi-level nesting beyond 3 levels uses a fixed-depth loop that does not recurse
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 251–387)
- Impact: Malformed or complex frontmatter silently produces incorrect parse results. The `parseMustHavesBlock()` function at line 399 uses a separate, different parsing approach for the same file format, creating inconsistency
- Fix approach: Replace with `js-yaml` or `gray-matter` — both are zero-dependency-friendly. Alternatively, switch plan/summary files to JSON frontmatter where deterministic parsing matters

**Shell command interpolation without full sanitization:**
- Issue: `isGitIgnored()` at line 211 uses string replacement to sanitize the path before passing to `execSync`, but the sanitization `replace(/[^a-zA-Z0-9._\-/]/g, '')` silently truncates path characters (e.g., spaces, parentheses) rather than quoting. This can cause the wrong path to be checked
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 209–218)
- Impact: Paths with spaces or special characters will be silently corrupted. The git check will return an incorrect result, potentially causing the tool to commit files that should be gitignored
- Fix approach: Use `execSync` with array-form args or shell-escape the path properly. The `execGit()` helper at line 221 does this correctly — reuse its escaping logic in `isGitIgnored()`

**Regex-based Markdown state surgery:**
- Issue: Numerous functions (`cmdStateUpdate`, `cmdStatePatch`, `cmdStateAddDecision`, `cmdStateAddBlocker`, `cmdPhaseComplete`, `cmdMilestoneComplete`, etc.) modify STATE.md and ROADMAP.md by applying regular expressions directly to raw Markdown text. This is fragile: any formatting variation in headings, bold markers, or whitespace breaks the patterns
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 1141–1534, 3200–3500)
- Impact: Silent update failures where `output({ updated: false })` is returned but callers may not check the result. Users see stale state. Concurrent modification (unlikely in solo use) would corrupt files
- Fix approach: Parse STATE.md into a structured object once, update in memory, serialize back. This is safer than line-by-line regex replacement

**`find` shell command used inside `cmdInitNewProject`:**
- Issue: `execSync('find . -maxdepth 3 ...')` at line 4386 runs a shell `find` command to detect whether a codebase exists. This is the only place in the tool that executes a raw OS command beyond git
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (line 4386)
- Impact: Fails on Windows. Inconsistent with the rest of the tool which uses `fs` directly. Pipes through `grep` which may not be present on all systems
- Fix approach: Replace with `fs.readdirSync` + recursive walk with depth limiting, consistent with how the rest of the file operates

**Duplicate business logic between `cmdListTodos` and `cmdInitTodos`:**
- Issue: The todo enumeration logic is copy-pasted between lines 524–558 and lines 4657–4713
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 524, 4657)
- Impact: Any fix to todo listing must be applied in two places. Already shows divergence: one returns `{ count, todos }`, the other wraps in a larger result object
- Fix approach: Extract a shared `listTodosInternal(cwd, area)` function, paralleling the pattern used by `findPhaseInternal`, `resolveModelInternal`, etc.

---

## Known Bugs

**`cmdCommit` returns wrong reason on git failure:**
- Symptoms: When `git commit` fails for any reason other than "nothing to commit," the tool still returns `reason: 'nothing_to_commit'` at line 1527
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 1521–1530)
- Trigger: Git commit fails due to a pre-commit hook, locked index, or permissions error
- Workaround: The `error` field is also returned, so callers can inspect it

**`cmdPhaseRemove` ROADMAP renumbering uses string replacement that can match substrings:**
- Symptoms: The phase renumbering loop at lines 2988–3015 replaces `Phase 8:` when iterating for `Phase 8`, but the regex `Phase\s+8(\s*:)` would also match `Phase 18:` if `oldNum = 8`
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 2988–3016)
- Trigger: Removing a single-digit phase when higher-numbered phases exist. For example, removing Phase 8 when Phase 18 is present could corrupt Phase 18's number
- Workaround: None currently. The iteration goes from `maxPhase` down to `removedInt+1`, which reduces but does not eliminate the risk

**`getMilestoneInfo` regex captures wrong version from complex ROADMAP files:**
- Symptoms: `versionMatch = roadmap.match(/v(\d+\.\d+)/)` at line 4228 returns the first version string found anywhere in the file, not necessarily the current milestone version
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 4225–4237)
- Trigger: A ROADMAP with multiple version references (e.g., a completed v1.0 entry followed by a v2.0 section) will return `v1.0` even when working on v2.0
- Workaround: Ensure the active milestone version appears first in ROADMAP.md

---

## Security Considerations

**`BRAVE_API_KEY` checked via environment variable only (no masking):**
- Risk: The Brave API key is read directly from `process.env.BRAVE_API_KEY`. If the tool is invoked from a logging shell wrapper or CI system, the key could be captured in command history or logs
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (line 2114)
- Current mitigation: Key only passed as environment variable, not as CLI argument
- Recommendations: Document that key must not be passed as CLI arg. The alternative file path (`~/.gsd/brave_api_key`) at line 4379 is good practice but unused for the actual API call

**Planned ADB server exposes local device with no documented auth:**
- Risk: The planned backend will run an ADB server to communicate with an Android device. ADB servers bind to localhost by default, but the FastAPI server wrapping it is described as network-accessible
- Files: `docs/ROUGH_IDEA_20260222.md` (line 38)
- Current mitigation: The idea mentions "some sort of auth token" for the backend, but no specifics
- Recommendations: Require JWT auth on all API endpoints from day one. The ADB server must be bound to loopback only; never expose ADB over the network

**Memory filesystem contains PII by design:**
- Risk: The planned memory system stores extracted facts, conversation history, personality profiles, photos, and communication patterns about third parties (dating app matches) in a local directory tree
- Files: `docs/ROUGH_IDEA_20260222.md` (lines 15–30)
- Current mitigation: None (pre-implementation)
- Recommendations: Document that the memory directory must not be backed up to cloud services in plaintext. Consider encryption at rest for the memory directory. Address data retention and deletion flows for when a contact is removed

**Agent tool access to git commit without signature:**
- Risk: The planned memory agent has access to `git add` and `git commit` operations. If the agent's commit tool is exploitable via prompt injection in stored messages, an attacker who controls conversation content could forge git history
- Files: `docs/ROUGH_IDEA_20260222.md` (line 32)
- Current mitigation: None (pre-implementation)
- Recommendations: Restrict agent git operations to a specific subdirectory. Consider sandboxing the memory git repo from the main project repo

---

## Performance Bottlenecks

**`cmdHistoryDigest` reads all SUMMARY.md files on every invocation:**
- Problem: The history digest command enumerates all phase directories (including archived milestones) and reads every SUMMARY.md file synchronously. For a project with many phases and milestones this is O(phases × plans) file reads
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 727–826)
- Cause: No caching; fully recomputed on each call
- Improvement path: Cache digest to `.planning/.cache/history-digest.json` and invalidate when any SUMMARY.md mtime changes

**`cmdRoadmapAnalyze` loads entire ROADMAP.md for every phase operation:**
- Problem: Several compound `init` commands call `getRoadmapPhaseInternal` per phase, each reading ROADMAP.md from disk
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 4176–4208)
- Cause: No memoization within a single process invocation
- Improvement path: Since each tool invocation is a separate process, caching within a process is of limited value. The real fix is reducing the number of tool invocations per workflow step

**LLM context management for long dating app conversations is unsolved:**
- Problem: The idea document identifies that conversations will exceed the LLM context window and relies on `/response/compact` to manage this
- Files: `docs/ROUGH_IDEA_20260222.md` (line 36)
- Cause: No implementation yet; the architecture assumes an OpenAI endpoint (`/response/compact`) that may not have stable semantics
- Improvement path: Design the conversation agent to work with explicit context windows from the start. Implement the markdown-file memory system first and treat it as the primary context source, not a fallback

---

## Fragile Areas

**ROADMAP.md format is load-bearing:**
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 908–990, 2956–3016)
- Why fragile: Dozens of regex patterns in `gsd-tools.cjs` depend on exact heading format (`## Phase N: Name`), checkbox format (`- [ ] **Phase N:**`), and table format. A single character difference (e.g., `### Phase` vs `## Phase`) can silently break phase detection, completion marking, and renumbering
- Safe modification: Always use `gsd-tools.cjs` commands to modify phase entries; never hand-edit ROADMAP.md structure
- Test coverage: `gsd-tools.test.cjs` tests phase operations but does not test malformed ROADMAP inputs

**STATE.md field names are case-sensitive and whitespace-sensitive:**
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 1169–1189, 1193–1206)
- Why fragile: `cmdStateUpdate` and `stateReplaceField` search for `**Field Name:**` with exact casing. The field name is passed by callers as a string literal in ~15 different call sites. If a STATE.md template is generated with slightly different capitalization (`Last session` vs `Last Session`), updates silently fail
- Safe modification: Keep STATE.md generation centralized through template scaffolding. Do not hand-edit field names
- Test coverage: Not directly tested; failures return `{ updated: false }` which callers may ignore

**Phase renumbering is not transactional:**
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 2843–2952)
- Why fragile: `cmdPhaseRemove` renames directories and files one-by-one, then updates ROADMAP.md, then updates STATE.md. If any step fails mid-operation (disk full, permissions), the project is left in a partially renumbered state with no rollback
- Safe modification: Always commit before running `phase remove`. The `--force` flag bypasses the executed-work check, making data loss easier
- Test coverage: Happy-path tests exist in `gsd-tools.test.cjs`; failure-mid-operation is not tested

---

## Scaling Limits

**Phase numbers limited to two-digit integers (01–99):**
- Current capacity: Phase numbers are normalized with `padStart(2, '0')`, meaning phases 01 through 99
- Limit: Phase 100+ would break directory naming and ROADMAP regex patterns that assume `\d{2}` format
- Scaling path: Low priority — a project with 100+ phases would have structural problems before numbering

**Single-user local-first architecture with no multi-device sync:**
- Current capacity: The designed system runs entirely on localhost. Memory files are local
- Limit: No sync between devices; if user runs the backend on a laptop, they cannot access conversation history from another machine
- Scaling path: The idea mentions "self-contained easy to install package" suggesting this is intentional scope. Add Syncthing or similar as an optional sync layer if needed

---

## Dependencies at Risk

**droidrun (unresolved — not yet a dependency):**
- Risk: The idea proposes building on droidrun but notes it may not be suitable for bots. The project has not yet been chosen; no `requirements.txt` or `go.mod` exists
- Impact: Entire device control layer
- Migration plan: Evaluate droidrun vs. pure ADB scripting vs. Accessibility Service before committing

**Node.js built-in YAML parsing (none used — hand-rolled):**
- Risk: The custom YAML parser in `gsd-tools.cjs` is a dependency-free implementation that covers only the GSD-specific frontmatter schema. Expanding the schema (new field types, deeper nesting) requires extending the parser
- Impact: Frontmatter read/write reliability for all planning documents
- Migration plan: Add `js-yaml` as a dev dependency to `gsd-tools.cjs`; the file already uses Node.js built-ins only, keeping it lightweight

---

## Missing Critical Features

**No application code exists:**
- Problem: The project has a detailed idea document but zero implementation. The entire application described in `docs/ROUGH_IDEA_20260222.md` — backend, frontend, database schema, ADB integration, LLM agents, memory system — is absent
- Blocks: Everything
- Priority: This is expected at this stage, but several architectural decisions in the idea are unvalidated and should be prototyped before full planning

**No validation of the OpenAI ChatGPT OAuth approach:**
- Problem: The plan assumes users can use their ChatGPT subscription to make API calls. This mechanism is undocumented publicly
- Blocks: LLM integration, cost model, user onboarding flow
- Priority: High — if this is not viable, the model selection and pricing strategy must change before planning begins

**No error recovery plan for mid-operation ADB failures:**
- Problem: The device control layer will issue ADB commands to interact with dating apps. The idea does not describe what happens when the device goes offline, the app crashes, or the screen layout changes
- Blocks: Production reliability
- Priority: Must be addressed in architecture phase

---

## Test Coverage Gaps

**GSD framework compound `init` commands are untested:**
- What's not tested: `cmdInitExecutePhase`, `cmdInitPlanPhase`, `cmdInitNewProject`, `cmdInitResume`, `cmdInitVerifyWork` and related compound commands that assemble multiple data sources
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 4239–4810), `.claude/get-shit-done/bin/gsd-tools.test.cjs`
- Risk: These commands are the primary interface used by GSD workflow agents. A regression would silently produce wrong model assignments, missing file paths, or incorrect phase detection without a test failing
- Priority: High

**Frontmatter CRUD set/merge/validate are minimally tested:**
- What's not tested: `cmdFrontmatterSet`, `cmdFrontmatterMerge`, `cmdFrontmatterValidate` error paths
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 2192–2350), `.claude/get-shit-done/bin/gsd-tools.test.cjs`
- Risk: Schema validation failures return structured errors; if callers do not check, malformed PLAN.md frontmatter propagates silently
- Priority: Medium

**Milestone complete operation is not tested:**
- What's not tested: `cmdMilestoneComplete` — archiving phase directories, generating MILESTONES.md, updating STATE.md on milestone boundary
- Files: `.claude/get-shit-done/bin/gsd-tools.cjs` (lines 3372–3505)
- Risk: Milestone completion is a high-stakes destructive operation (moves phase directories). A bug here could lose planning history
- Priority: High

---

*Concerns audit: 2026-02-22*
