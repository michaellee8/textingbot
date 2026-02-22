# Prompt Caching Architecture

## 1. Overview

TextingBot uses OpenAI's automatic prompt caching to minimize API costs for per-person conversation threads. The core insight: every API call for a given person reuses the same **stable prefix** (system instructions + user profile + person dossier), while only the **dynamic suffix** (recent messages + task instructions) changes between requests.

OpenAI automatically caches prompt prefixes that are at least 1024 tokens long. Cached prefixes receive a 50% discount on input token pricing, with cache entries persisting for 5-10 minutes of inactivity (or up to 24 hours for supported models). By structuring our prompts with a deterministic, byte-identical prefix, we ensure maximum cache hit rates across all requests for the same person.

**Cost impact:** For a typical conversation with a 2000-token stable prefix and 500-token dynamic suffix, caching saves ~40% on input token costs per request after the first call. Over hundreds of daily interactions across multiple contacts, this compounds into significant savings.

## 2. Prompt Structure

The prompt is divided into two segments: a **stable prefix** (cached) and a **dynamic suffix** (not cached). The order of components is fixed and must remain byte-identical across requests for the same person.

### STABLE PREFIX (cached)

The stable prefix consists of three message blocks, always in this exact order:

1. **System Instruction** (developer role)
   - Texting assistant persona definition
   - Behavioral rules: match user's communication style, reference known facts, maintain context awareness
   - Tool definitions for dossier updates (read/write memory files)
   - Draft generation guidelines: tone variation, length matching, emoji/slang calibration
   - Constraints: never fabricate facts, flag uncertain information, respect user preferences
   - Response formatting rules: no timestamps in output, natural message flow

2. **User Profile** (user role, prefixed with `[USER PROFILE]`)
   - Contents of `me/communication_style.md` -- how the user typically texts
   - Contents of `me/personality.md` -- user's personality traits, humor style, interests
   - Contents of `me/preferences.md` -- texting preferences (response length, emoji usage, formality)
   - Files read in fixed alphabetical order: communication_style.md, personality.md, preferences.md
   - Each file's content is separated by a double newline and preceded by its filename as a sub-header

3. **Person Dossier** (user role, prefixed with `[PERSON DOSSIER: {slug}]`)
   - Contents of `{person_slug}/communication_style.md`
   - Contents of `{person_slug}/important_dates.md`
   - Contents of `{person_slug}/important_facts.md`
   - Contents of `{person_slug}/personality.md`
   - Contents of `{person_slug}/preferences.md`
   - Contents of `{person_slug}/short_term_facts.md`
   - Contents of `{person_slug}/specific_communication_style.md`
   - Files read in fixed alphabetical order (7 files)
   - Each file's content separated by a double newline and preceded by its filename as a sub-header

### DYNAMIC SUFFIX (not cached)

4. **Recent Messages** (user role, prefixed with `[RECENT MESSAGES]`)
   - Messages since the last agent timestamp, formatted as a conversation log
   - Each message includes: direction (incoming/outgoing), timestamp, and content
   - Only new messages since the last agent processing are included

5. **Task Instruction** (user role)
   - The specific task for this API call (e.g., "Generate 3 draft replies with different tones")
   - Task-specific parameters (target tone, length constraints, context notes)
   - This is always the final message in the input list

### Visual Structure

```
[CACHED PREFIX - byte-identical across requests for same person]
  |-- developer: System instructions (~500+ tokens)
  |-- user: [USER PROFILE] me/ dossier files (~200+ tokens)
  |-- user: [PERSON DOSSIER: sarah] person dossier files (~300+ tokens)

[DYNAMIC SUFFIX - changes per request]
  |-- user: [RECENT MESSAGES] new messages since last check
  |-- user: Task instruction (generate drafts, analyze, etc.)
```

## 3. Cache Requirements

### Minimum Token Threshold
- The stable prefix must contain at least **1024 tokens** for OpenAI's automatic caching to activate
- The system instructions alone should be ~500 tokens; combined with user profile and person dossier, the prefix comfortably exceeds this threshold
- Even for new contacts with minimal dossier content, the system instructions ensure the minimum is met

### Byte-Identical Prefix
- The stable prefix must be **byte-identical** across requests for caching to work
- No timestamps, random values, or variable whitespace in the prefix
- File contents must be read and concatenated in a deterministic order (alphabetical by filename)
- Empty dossier files (header-only) are still included to maintain structural consistency
- Separator strings between sections are fixed constants

### Deterministic Content Ordering
- Me/ dossier files: always `communication_style.md`, `personality.md`, `preferences.md` (alphabetical)
- Person dossier files: always 7 files in alphabetical order
- This ordering is enforced by sorting filenames before reading, not by filesystem listing order

### Stateless Mode
- All API calls use `store=False` to prevent OpenAI from storing conversation state server-side
- Thread persistence is managed locally (see Section 5)
- This ensures full control over conversation data and avoids dependency on OpenAI's state management

## 4. Cache Invalidation Rules

Cache invalidation is conservative -- the stable prefix is only rebuilt when the underlying dossier content actually changes in a way that requires immediate reflection.

### LLM Updates to Dossier Files (via tools): NO invalidation
- When the texting agent updates a dossier file through its tools, the in-memory thread continues with the existing prefix
- The updated content will be incorporated on the next full thread rebuild (compaction or restart)
- Rationale: tool-based updates are incremental and the agent already knows the new information (it just wrote it)

### User Manual Edits (via UI): INVALIDATE
- When the user manually edits a dossier file through the desktop UI, the cache is invalidated
- The thread is rebuilt with the updated dossier content + the 50 most recent messages
- Rationale: user edits may contradict or correct agent assumptions; the agent must see the changes immediately

### New Messages Arriving: NO invalidation
- New incoming/outgoing messages are appended to the dynamic suffix
- The stable prefix remains unchanged
- This is the most common case and preserves the cache

### Context Compaction: FULL REBUILD
- When the thread approaches the context limit, compaction triggers a full rebuild
- After compaction, all dossier files are re-read to construct a fresh stable prefix
- The compacted thread starts with the latest dossier content

### Summary of Invalidation Rules

| Event | Invalidate Cache? | Action |
|-------|-------------------|--------|
| LLM updates dossier via tools | No | Continue with existing prefix |
| User edits dossier via UI | Yes | Rebuild thread with updated prefix + 50 recent messages |
| New messages arrive | No | Append to dynamic suffix |
| Context compaction | Yes (full rebuild) | Re-read all dossier files, rebuild prefix |
| Application restart | Yes (fresh start) | Load dossier files from disk, rebuild prefix |

## 5. Local Thread Persistence

### Design Principle
The full LLM conversation thread is stored locally, not on OpenAI's servers. Every API call uses `store=False` for stateless operation on OpenAI's side.

### Thread Structure
- A thread is an ordered list of messages (role + content pairs) stored in memory during operation
- Threads are persisted to disk as JSON files for crash recovery and restart continuity
- Each person has their own thread, identified by person_slug

### Incremental Updates
- Only new messages since the last agent timestamp are appended to the thread
- The agent_state table tracks the last processed timestamp per agent type
- On each processing cycle:
  1. Query messages where `timestamp > last_agent_timestamp`
  2. Format new messages and append to the thread's dynamic section
  3. Update the agent timestamp after successful processing

### Thread File Format
```json
{
  "person_slug": "sarah",
  "created_at": "2026-02-22T10:00:00Z",
  "last_updated": "2026-02-22T14:30:00Z",
  "messages": [
    {"role": "developer", "content": "...system instructions..."},
    {"role": "user", "content": "[USER PROFILE]\n..."},
    {"role": "user", "content": "[PERSON DOSSIER: sarah]\n..."},
    {"role": "user", "content": "[RECENT MESSAGES]\n..."},
    {"role": "assistant", "content": "...agent response..."},
    {"role": "user", "content": "[RECENT MESSAGES]\n...newer messages..."}
  ]
}
```

### Persistence Strategy
- Thread is kept in memory during active operation
- Persisted to disk after each successful API call
- On application restart: load thread from disk, verify dossier content matches (rebuild prefix if dossier files changed on disk)

## 6. Draft Generation

### Flow
1. The system appends an ephemeral draft generation request to the thread:
   - "Generate 3 draft replies to the latest message(s). Vary the tone: one casual, one warm, one playful. Match the user's communication style and reference relevant facts from the dossier."
2. The API call returns draft responses
3. Drafts are stored in the `drafts` table with:
   - `person_slug`: which person the drafts are for
   - `content`: the draft text
   - `tone`: the detected/intended tone
   - `status`: starts as `pending`

### Draft Lifecycle
- **pending**: generated, awaiting user action
- **approved**: user selected this draft to send as-is
- **edited**: user modified the draft before sending
- **dismissed**: user rejected this draft
- **sent**: draft was sent (either approved or edited version)

### Thread Isolation
- The draft generation request is NOT added back to the conversation thread
- The assistant's draft response is NOT added back to the conversation thread
- Drafts exist only in the database for user selection
- When the user sends a message (draft-based or manual), only the final sent message is added to the thread
- This prevents draft artifacts from polluting the conversation context

### Multiple Drafts
- Unused drafts from previous generation rounds remain available
- New draft generation does not invalidate old pending drafts
- The UI presents all pending drafts for the user to choose from

## 7. Compaction Flow

### Detection
- Track approximate token count of the conversation thread after each API call
- Use `response.usage.total_tokens` as the running count
- Trigger compaction when total tokens approach the model's context limit (e.g., 80% of max context window)

### Pre-Compaction: Fact Extraction
Before compacting, extract and preserve important information from older messages:
1. Identify messages that will be removed by compaction (older portion of the thread)
2. Summarize key facts, events, preferences, and relationship updates from those messages
3. Write summaries into appropriate dossier files:
   - New facts -> `important_facts.md` or `short_term_facts.md`
   - Date-related items -> `important_dates.md`
   - Communication pattern changes -> `specific_communication_style.md`
4. Commit dossier updates to the memory git repo

### Compaction Execution
1. Call the OpenAI truncation/compaction endpoint to reduce the thread
2. The compacted thread retains the most recent and most relevant messages

### Post-Compaction: Prefix Rebuild
1. Re-read all dossier files from disk (they now include facts extracted from compacted messages)
2. Rebuild the stable prefix with updated content
3. Construct the new thread: fresh stable prefix + compacted messages
4. Resume normal operation with the reduced-size thread

### Compaction Guarantees
- No information is permanently lost -- important facts are extracted to dossier files before compaction
- The git history preserves the full dossier evolution
- Post-compaction prefix reflects the latest state of all memory files
- Token count after compaction should be well below the trigger threshold

---

*Architecture designed: 2026-02-22*
*Applies to: Phase 1 Foundation and all subsequent phases using OpenAI API*
