---
phase: 01-foundation
plan: 04
subsystem: prompt-caching
tags: [openai, prompt-caching, responses-api, dossier, architecture]

# Dependency graph
requires:
  - phase: 01-02
    provides: "FastAPI app with lifespan, services package"
  - phase: 01-03
    provides: "Memory filesystem with dossier directories, me/ and person dossier files"
provides:
  - "Prompt caching architecture design document (7 sections)"
  - "Prompt builder module: build_stable_prefix, build_dynamic_suffix, build_full_prompt"
  - "Deterministic byte-identical prefix construction from dossier files"
  - "Validation test confirming cached_tokens > 0 (with API key)"
affects: [03-texting-agent, 04-prompt-management, 06-vector-search]

# Tech tracking
tech-stack:
  added: []
  patterns: [stable-prefix-dynamic-suffix, deterministic-file-ordering, dossier-to-prompt-construction]

key-files:
  created:
    - docs/PROMPT_CACHING_ARCHITECTURE.md
    - src/textingbot/services/prompt_builder.py
    - tests/test_prompt_caching.py
  modified: []

key-decisions:
  - "Files read in fixed alphabetical order for byte-identical prefix across calls"
  - "Empty dossier files still included in prefix to maintain structural consistency"
  - "System instructions ~500 tokens to ensure prefix exceeds 1024-token cache threshold even with minimal dossier content"
  - "gpt-4o-mini used for validation test (cheaper, same caching mechanism as production model)"

patterns-established:
  - "Stable prefix structure: developer (system instructions) + user (me/ profile) + user (person dossier)"
  - "Dynamic suffix structure: user (recent messages) + user (task instruction)"
  - "Dossier-to-prompt: each file gets a sub-header, concatenated with double newlines"
  - "Cache invalidation: only on user manual edit or compaction, not on LLM tool updates or new messages"

requirements-completed: [TEXT-09]

# Metrics
duration: 4min
completed: 2026-02-22
---

# Phase 1 Plan 04: Prompt Caching Architecture Summary

**Prompt caching architecture with deterministic prefix builder (system instructions + me/ dossier + person dossier) and OpenAI cached_tokens validation test**

## Performance

- **Duration:** 4 min
- **Started:** 2026-02-22T14:21:53Z
- **Completed:** 2026-02-22T14:26:05Z
- **Tasks:** 2
- **Files modified:** 3

## Accomplishments
- Architecture document (235 lines, 7 sections) fully describing: prompt structure, cache requirements, invalidation rules, local thread persistence, draft generation, and compaction flow
- Prompt builder module with deterministic file ordering that constructs byte-identical stable prefixes for OpenAI caching
- 3 offline tests verifying prefix determinism, minimum token threshold (1024+), and full prompt structure
- Live validation test (with API key) confirming cached_tokens > 0 on second invocation
- All 44 project tests pass with zero regressions

## Task Commits

Each task was committed atomically:

1. **Task 1: Prompt caching architecture document and prompt builder module** - `8938548` (feat)
2. **Task 2: Prompt caching validation test** - `ea79cb4` (feat)

## Files Created/Modified
- `docs/PROMPT_CACHING_ARCHITECTURE.md` - Complete prompt caching design document with 7 sections (235 lines)
- `src/textingbot/services/prompt_builder.py` - Prompt prefix builder reading dossier files in deterministic order
- `tests/test_prompt_caching.py` - 4 tests: prefix determinism, minimum tokens, prompt structure, live cache validation

## Decisions Made
- Files read in fixed alphabetical order (not filesystem listing order) for deterministic byte-identical output
- Empty dossier files are always included in the prefix to maintain structural consistency across calls
- System instructions are ~500 tokens of detailed texting assistant persona, ensuring the prefix exceeds the 1024-token minimum even with minimal dossier content
- Validation test uses gpt-4o-mini for cost efficiency -- caching mechanism is the same across all supported models
- Each dossier file gets a sub-header in the prompt for readability; files concatenated with double newlines

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered
None

## User Setup Required

For the live validation test (`test_prompt_caching_validates`), an OpenAI API key is required:
- Set `TEXTINGBOT_OPENAI_API_KEY` environment variable
- Run: `TEXTINGBOT_OPENAI_API_KEY=sk-... uv run pytest tests/test_prompt_caching.py::test_prompt_caching_validates -v`
- All other tests run without any API key

## Next Phase Readiness
- Prompt builder module ready for texting agent integration in Phase 3
- Architecture document serves as reference for thread management, draft generation, and compaction implementation
- Cache invalidation rules defined for Phase 4 (prompt management) implementation
- All 44 tests passing, zero regressions from previous plans

## Self-Check: PASSED

All 3 files verified present. Both task commits (8938548, ea79cb4) verified in git log.

---
*Phase: 01-foundation*
*Completed: 2026-02-22*
