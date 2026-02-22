---
phase: 01-foundation
plan: 03
subsystem: memory
tags: [gitpython, filesystem, markdown, dossier, slug, deduplication, fastapi]

# Dependency graph
requires:
  - phase: 01-01
    provides: "libSQL database with schema, fixed INSERT queries, read_query helper"
  - phase: 01-02
    provides: "FastAPI app with lifespan, JWT auth dependency, v1 router, TestClient fixture pattern"
provides:
  - "Per-person markdown dossier directories (7 files) with git tracking"
  - "me/ directory with 3 markdown files"
  - "Memory git repository with gitignored medias/ directories"
  - "Person slug generation with deduplication (sarah, sarah-2, sarah-3)"
  - "Person creation service: DB + name mapping + contact management + dossier"
  - "Name mapping updates with change logging (is_current flag)"
  - "Person lookup by app_name + username"
  - "Person REST API: POST /persons, GET /persons, GET /persons/{slug}"
affects: [01-04, 02-device-control, 03-texting-agent, 05-desktop-ui]

# Tech tracking
tech-stack:
  added: []
  patterns: [threading-lock-git-serialization, immutable-slug-convention, dossier-7-file-structure, me-3-file-structure, git-only-add-commit]

key-files:
  created:
    - src/textingbot/memory/__init__.py
    - src/textingbot/memory/git_ops.py
    - src/textingbot/memory/filesystem.py
    - src/textingbot/services/person_service.py
    - src/textingbot/api/v1/persons.py
    - tests/test_memory.py
    - tests/test_persons.py
  modified:
    - src/textingbot/api/v1/router.py
    - src/textingbot/main.py

key-decisions:
  - "threading.Lock serializes all git index operations to prevent index.lock conflicts"
  - "Git operations restricted to add + commit only (no reset, revert, checkout per MEMO-08)"
  - "Dossier files initialized with section headers only -- agent populates over time"
  - "Slug format: lowercase first name, regex strips non-alphanumeric (keeps hyphens)"
  - "Memory repo initialized in FastAPI lifespan alongside DB init"
  - "API test fixture overrides both database_path and memory_root for full isolation"

patterns-established:
  - "Memory git repo: init_memory_repo creates repo + .gitignore, idempotent on re-call"
  - "Dossier creation: create_person_dossier handles file creation + git commit atomically"
  - "Slug deduplication: query existing slugs, find max suffix, increment"
  - "Name mapping change logging: mark old is_current=0, insert new is_current=1"
  - "Person creation flow: generate_slug -> insert_person -> insert_name_mapping -> insert_contact_management -> create_person_dossier"

requirements-completed: [MEMO-04, MEMO-05, MEMO-06, MEMO-08]

# Metrics
duration: 3min
completed: 2026-02-22
---

# Phase 1 Plan 03: Memory Filesystem and Person Slug Service Summary

**Git-tracked per-person markdown dossier system (7 files + medias/) with slug deduplication service and person CRUD API**

## Performance

- **Duration:** 3 min
- **Started:** 2026-02-22T14:15:26Z
- **Completed:** 2026-02-22T14:19:23Z
- **Tasks:** 2
- **Files modified:** 9

## Accomplishments
- Memory filesystem with git-tracked dossier directories: 7-file person dossiers, 3-file me/ directory, gitignored medias/ subdirectories
- Git operations module with threading.Lock serialization and restricted-to-add+commit interface (MEMO-08 compliant)
- Person slug generation with deduplication: sarah -> sarah-2 -> sarah-3
- Complete person creation flow: DB entry + name mapping + contact management + filesystem dossier in one atomic operation
- 20 new tests (10 memory + 10 persons) all passing, 41 total tests in project

## Task Commits

Each task was committed atomically:

1. **Task 1: Memory filesystem with git-tracked dossier directories** - `40b7205` (feat)
2. **Task 2: Person slug service with deduplication and API endpoints** - `c13d079` (feat)

## Files Created/Modified
- `src/textingbot/memory/__init__.py` - Re-exports filesystem and git_ops functions
- `src/textingbot/memory/git_ops.py` - Git init, add+commit, stage with threading.Lock serialization
- `src/textingbot/memory/filesystem.py` - Dossier creation (7-file person, 3-file me/), file constants, headers
- `src/textingbot/services/person_service.py` - Slug generation, person creation, name mapping, username lookup
- `src/textingbot/api/v1/persons.py` - REST API: POST /persons (201), GET /persons, GET /persons/{slug}
- `src/textingbot/api/v1/router.py` - Added persons router to v1 API
- `src/textingbot/main.py` - Added init_memory_repo to app lifespan
- `tests/test_memory.py` - 10 tests: init, dossier creation, gitignore, headers, commits, idempotency
- `tests/test_persons.py` - 10 tests: slug generation, service layer, name mappings, API endpoints

## Decisions Made
- Used threading.Lock to serialize git index operations -- prevents index.lock conflicts when concurrent coroutines access the repo
- Git operations restricted to add + commit only (no destructive ops) per MEMO-08 design constraint
- Dossier files initialized with section headers only -- matches user decision for minimal bootstrapping
- Memory repo initialized in FastAPI lifespan so it's available before any API requests
- API test fixture overrides both database_path and memory_root settings for full test isolation

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed test ordering assumption in name mapping test**
- **Found during:** Task 2 (person test execution)
- **Issue:** ORDER BY created_at returned non-deterministic results when both rows had identical timestamps (inserted in same second)
- **Fix:** Changed to ORDER BY id for reliable insertion-order sorting
- **Files modified:** tests/test_persons.py
- **Verification:** test_name_mapping_update passes consistently
- **Committed in:** c13d079 (Task 2 commit)

**2. [Rule 1 - Bug] Fixed shared DB state in API tests**
- **Found during:** Task 2 (person API test execution)
- **Issue:** API test client fixture only overrode memory_root but not database_path, causing leftover data from previous test runs to pollute slug generation assertions
- **Fix:** Added database_path override to tmp_path in client fixture for full test isolation
- **Files modified:** tests/test_persons.py
- **Verification:** test_persons_api_create passes with correct slug "sarah" (not "sarah-2")
- **Committed in:** c13d079 (Task 2 commit)

---

**Total deviations:** 2 auto-fixed (2 bugs in tests)
**Impact on plan:** Both fixes necessary for correct test isolation. No scope creep.

## Issues Encountered
None beyond the auto-fixed deviations above.

## User Setup Required
None - no external service configuration required.

## Next Phase Readiness
- Memory filesystem fully operational for agent dossier operations in Phase 3
- Person slug service ready for device scan contact creation in Phase 2
- Name mapping system ready for cross-app identity linking
- Person API endpoints available for desktop UI in Phase 5
- All 41 tests passing with no regressions

## Self-Check: PASSED

All 9 files verified present. Both task commits (40b7205, c13d079) verified in git log.

---
*Phase: 01-foundation*
*Completed: 2026-02-22*
