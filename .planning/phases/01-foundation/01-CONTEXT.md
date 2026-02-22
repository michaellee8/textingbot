# Phase 1: Foundation - Context

**Gathered:** 2026-02-22
**Status:** Ready for planning

<domain>
## Phase Boundary

Database schema, FastAPI skeleton, JWT auth, markdown memory filesystem, and prompt caching design. This phase delivers the data layer and API foundation that both the device control agent (Phase 2) and texting agent (Phase 3) build on. No agent logic, no frontend UI, no message sending.

</domain>

<decisions>
## Implementation Decisions

### Person identity system
- Slug format: first name seen, lowercased (e.g., "sarah", "mike")
- Duplicate names: incrementing suffix ("sarah", "sarah-2", "sarah-3")
- Cross-app identity: auto-suggest when bot detects similar names/patterns across apps, user confirms the link
- Name changes: update the username-to-slug mapping silently, but log the change in the person's dossier (e.g., "Previously known as X")
- Slug is immutable — never renamed, even if person changes username or display name
- Contact allowlist/denylist: users select which contacts the system manages. During initial setup, user chooses which contacts to scan. Schema must include contact management table with allow/deny status

### Memory file bootstrapping
- New person dossier: 7 files created with section headers only, no template content. Agent populates over time
- File boundary: loose separation between dossier files. Files are guidelines, not strict buckets. Agent puts info where it fits best
- specific_communication_style.md: includes real message snippets as examples (e.g., "Uses 'lol' frequently with Sarah, more formal with Mike")
- Git: single repo covering all person directories + me/. One history for everything
- Git commits: one commit per agent update batch (e.g., "update sarah dossier after 3 new messages"), not per individual file change
- me/ directory: populated by initial device scan that analyzes all existing messages to build communication style, personality, and preferences. User can modify after generation
- Initial scan scope: full scan builds me/ profile AND creates dossiers for all selected contacts with existing conversation history
- Media: no hard limits on per-person media directory. If a person's media folder gets large, prompt the user asking if they want to clean up. Agent cannot delete media

### Auth token lifecycle
- Temp token URL: 5-minute expiry, single-use (first browser to exchange it wins)
- Session: no expiry — it's localhost-only, once authenticated the session persists indefinitely
- Token storage: JWT stored in IndexedDB/localStorage on the browser
- Unauthenticated access: check for existing valid token in local storage first. If found, use it silently. If not found, show instruction page ("Open the system tray app and click 'Open in Browser' to get a new link")

### Prompt caching architecture
- Stable prefix (cached): system instructions + me/ dossier + per-person dossier
- Local thread persistence: save the full LLM conversation thread locally, not on OpenAI's servers. Stateless on OpenAI's side
- Incremental updates: only append new messages (since last agent timestamp) to the local thread
- Cache invalidation: only when the USER manually edits a dossier file (not when the LLM updates it via tools). On invalidation, rebuild thread with updated dossier + 50 most recent messages
- Draft generation: append ephemeral "generate 3 reply drafts" request. Drafts stored separately in DB, never added back into the conversation thread. Unused drafts stay available for user selection
- Compaction: summarize older messages into dossier files before compacting the thread, then re-read memory files post-compaction. Nothing important is lost
- Phase 1 deliverable: architecture design document + validation test confirming cached_tokens > 0 on second invocation

### Claude's Discretion
- Database schema details (table structures, indexes, column types)
- FastAPI project structure and middleware stack
- Git repo initialization and hook configuration
- JWT implementation details (signing algorithm, token structure)
- libSQL connection pooling and configuration

</decisions>

<specifics>
## Specific Ideas

- "The initial setup of the bot should scan all messages on my device, and then learn the me/ profile" — first-run experience is a full device scan that builds the user's profile and all selected contact dossiers
- User's rough idea doc (docs/ROUGH_IDEA_20260222.md) describes the full vision — the texting agent maintains a per-person LLM thread with timestamp-based new message detection
- "The agent should not rebuild context from scratch" — local thread is persistent and incrementally updated, only rebuilt on user-initiated dossier edits
- Drafts are ephemeral requests to the LLM, not part of the conversation thread — they exist only in the DB for user selection
- References codex (OpenAI OAuth), droidrun (device control), and openclaw (ChatGPT subscription OAuth) as reference implementations

</specifics>

<deferred>
## Deferred Ideas

- Initial device scan implementation — requires Phase 2 (device control) and Phase 3 (texting agent analysis). Phase 1 designs the schema and filesystem to support it
- Contact allowlist UI — Phase 7 settings UI. Phase 1 creates the schema table

</deferred>

---

*Phase: 01-foundation*
*Context gathered: 2026-02-22*
