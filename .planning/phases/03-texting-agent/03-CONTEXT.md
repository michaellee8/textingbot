# Phase 3: Texting Agent - Context

**Gathered:** 2026-02-23
**Status:** Ready for planning

<domain>
## Phase Boundary

The texting agent reads conversation history and per-person memories, then produces contextually aware draft responses per conversation. It also updates memory files based on new conversation content. The agent has NO write access to the message database — it is a read-only consumer of what the device control agent produces. Sending messages, the approval UI, and the orchestrator loop are Phase 4.

</domain>

<decisions>
## Implementation Decisions

### Draft generation
- Generate 4-5 draft options per conversation (not 2-3 as originally spec'd) — more choices for the user
- Drafts vary in both tone AND length — each draft is a meaningfully different option
- 3-4 drafts match the user's communication style; 1 "wildcard" draft intentionally deviates (e.g., more formal, more playful than usual)
- Each draft is labeled with a short tag describing its angle (e.g., "playful", "short & direct", "detailed")
- All drafts generated in a single batch LLM call (not streamed one by one)
- Drafts reference communication style memories (me/ + person-specific)
- Agent detects conversation stage on dating apps (opener vs deep convo vs asking out) and adjusts draft style accordingly
- Agent detects "no reply needed" situations (e.g., thumbs up, conversation-ending messages) and recommends not replying instead of generating drafts

### Draft modification flow
- User picks a draft, then can instruct the LLM to make modifications ("make it shorter", "add a joke", etc.)
- Modification call only sees the selected draft + user's instruction (not all draft options)
- Soft limit on modification rounds: after 3-4 rounds, suggest "maybe just edit the text directly?" but allow continuing
- This is LLM-assisted editing, distinct from Phase 4's manual text editing before send

### Multi-message replies
- When multiple pending messages each warrant a reply (e.g., two separate questions), the agent can generate a set of messages replying to each, rather than one combined reply

### Memory into prompts
- Always load the FULL person dossier (all 7 files) every time — no selective loading
- Always load me/ dossier alongside person dossier — agent always knows both sides
- Include media file descriptions/captions from the person's medias/ folder (not raw images)
- Include recent posts/profile data from the person alongside conversation messages — agent can reference what they posted
- Sliding window of ~100 messages for conversation history
- One persistent thread per person via OpenAI Responses API (established architecture) — significantly saves token consumption through prompt caching

### Memory updates
- Separate step from draft generation: main thread processes new messages and updates memories, then fork the thread to generate drafts
- Reuse prompt cache prefixes between memory update and draft generation
- Only update memory when noteworthy facts are detected — not every cycle
- Agent can update all 7 dossier files (full autonomy to organize facts where they belong)
- Git commits batched per processing cycle (not per individual file change)

### Regeneration behavior
- When new messages arrive while drafts are pending: notify user ("New messages received — drafts updated") and replace old drafts with new ones
- Debounce: wait a few seconds after last new message before regenerating — avoids wasted work when multiple messages are incoming
- If user is actively in the draft modification flow, don't interrupt — show notification, let user choose to regen or continue editing
- Prioritize conversations with new messages over others in each polling cycle
- Immediate regeneration after debounce period (don't batch across conversations)

### Claude's Discretion
- Exact debounce timing for regeneration
- How to detect "no reply needed" situations (heuristic vs LLM judgment)
- Conversation stage detection implementation details
- Draft label taxonomy (which tags/labels to use)
- How to determine what's "noteworthy" for memory updates
- Thread forking implementation details with the Responses API

</decisions>

<specifics>
## Specific Ideas

- Multi-message draft sets: when someone sends multiple separate topics, agent can draft a response to each rather than one combined message
- "No reply recommended" should be an explicit option the user sees, not just silence
- Communication style matching is core to every draft — not an afterthought
- The main thread / forked thread architecture: main thread is the persistent state (memory updates happen here), forked thread is disposable (draft generation happens here, discarded after)

</specifics>

<deferred>
## Deferred Ideas

- LLM-assisted draft modification could evolve into a full "chat with the agent about what to say" feature — future enhancement
- Draft quality scoring / learning from which drafts the user picks — future phase

</deferred>

---

*Phase: 03-texting-agent*
*Context gathered: 2026-02-23*
