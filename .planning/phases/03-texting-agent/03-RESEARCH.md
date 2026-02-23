# Phase 3: Texting Agent - Research

**Researched:** 2026-02-23
**Domain:** LLM agent loop (OpenAI Responses API), conversation thread management, draft generation, memory updates via function calling, structured outputs
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **Draft generation:** Generate 4-5 draft options per conversation (not 2-3 as originally spec'd); drafts vary in both tone AND length; 3-4 drafts match user's communication style with 1 "wildcard" draft that intentionally deviates; each draft labeled with a short tag describing its angle (e.g., "playful", "short & direct", "detailed"); all drafts generated in a single batch LLM call; drafts reference communication style memories (me/ + person-specific); agent detects conversation stage on dating apps (opener vs deep convo vs asking out) and adjusts draft style; agent detects "no reply needed" situations and recommends not replying instead of generating drafts
- **Draft modification flow:** User picks a draft, then can instruct the LLM to make modifications ("make it shorter", "add a joke", etc.); modification call only sees the selected draft + user's instruction (not all draft options); soft limit on modification rounds: after 3-4 rounds, suggest "maybe just edit the text directly?" but allow continuing; this is LLM-assisted editing, distinct from Phase 4's manual text editing before send
- **Multi-message replies:** When multiple pending messages each warrant a reply, the agent can generate a set of messages replying to each, rather than one combined reply
- **Memory into prompts:** Always load the FULL person dossier (all 7 files) every time -- no selective loading; always load me/ dossier alongside person dossier; include media file descriptions/captions from the person's medias/ folder (not raw images); include recent posts/profile data from the person alongside conversation messages; sliding window of ~100 messages for conversation history; one persistent thread per person via OpenAI Responses API (established architecture); significantly saves token consumption through prompt caching
- **Memory updates:** Separate step from draft generation: main thread processes new messages and updates memories, then fork the thread to generate drafts; reuse prompt cache prefixes between memory update and draft generation; only update memory when noteworthy facts are detected -- not every cycle; agent can update all 7 dossier files (full autonomy to organize facts where they belong); git commits batched per processing cycle (not per individual file change)
- **Regeneration behavior:** When new messages arrive while drafts are pending: notify user ("New messages received -- drafts updated") and replace old drafts with new ones; debounce: wait a few seconds after last new message before regenerating; if user is actively in draft modification flow, don't interrupt -- show notification, let user choose to regen or continue editing; prioritize conversations with new messages over others in each polling cycle; immediate regeneration after debounce period (don't batch across conversations)

### Claude's Discretion
- Exact debounce timing for regeneration
- How to detect "no reply needed" situations (heuristic vs LLM judgment)
- Conversation stage detection implementation details
- Draft label taxonomy (which tags/labels to use)
- How to determine what's "noteworthy" for memory updates
- Thread forking implementation details with the Responses API

### Deferred Ideas (OUT OF SCOPE)
- LLM-assisted draft modification could evolve into a full "chat with the agent about what to say" feature -- future enhancement
- Draft quality scoring / learning from which drafts the user picks -- future phase
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| TEXT-01 | Texting agent maintains an LLM thread per person using GPT-5.3-codex via OpenAI Responses API | Manual local thread management with `store=false`; thread persisted as JSON on disk; `responses.create()` with full input history each call; prompt caching provides token savings automatically (Architecture section) |
| TEXT-02 | Texting agent produces 2-3 draft response suggestions per conversation with different tones/angles | User decision expands to 4-5 drafts; structured output via `responses.parse()` with Pydantic model for typed draft objects; single batch call pattern (Draft Generation section) |
| TEXT-03 | New messages arriving before user picks drafts cause agent to re-receive messages and reproduce drafts | Async debounce pattern: cancel pending draft generation, wait for quiet period, regenerate with updated message window; asyncio.Task cancellation pattern (Regeneration section) |
| TEXT-04 | Texting agent reads per-person markdown dossiers and me/ dossier for contextually aware responses | Existing `prompt_builder.build_stable_prefix()` already constructs this; extend to include media descriptions and posts in dynamic suffix (Memory Into Prompts section) |
| TEXT-07 | Texting agent updates per-person markdown memories based on new conversation content | Function calling tools for dossier file updates; memory update runs on main thread before draft generation fork; git commits batched per cycle (Memory Updates section) |
| TEXT-10 | Texting agent does NOT have tools to add messages/posts/media to DB -- only device control agent has those | Enforce by defining ONLY memory-update tools (read/write dossier files, read DB); no `insert_message`, `insert_post`, `insert_media_ref` tools exposed (Write Separation section) |
| TEXT-11 | Texting agent's last active timestamp stored in DB; all new DB items after timestamp are fed to agent thread | `agent_state` table already exists with `last_active_at`; query `messages WHERE timestamp > last_active_at AND person_slug = ?`; update timestamp after processing (Agent Timestamp section) |
</phase_requirements>

## Summary

Phase 3 builds the core texting agent: an LLM-powered loop that reads new conversation messages, updates person memory files, and generates contextually aware draft responses. The agent uses the OpenAI Responses API with **local thread management** (`store=false`, manual conversation history in memory/disk) rather than server-side state, preserving the privacy-first architecture established in Phase 1. Prompt caching works automatically regardless of the `store` parameter, providing 50-90% input token cost reduction when the stable prefix (system instructions + dossiers) is byte-identical across calls.

The core architecture is a two-phase processing loop per person: (1) **Memory Update Phase** -- the main thread ingests new messages, detects noteworthy facts via LLM function calling, and writes updates to dossier markdown files; (2) **Draft Generation Phase** -- a forked copy of the conversation context (main thread state + draft generation task instruction) is sent as a separate API call, and the response is parsed into structured draft objects. The fork is "disposable" -- its response is never appended back to the main thread, preventing draft artifacts from polluting conversation context.

The most important design decisions are: (1) structured outputs via `client.responses.parse()` with Pydantic models for type-safe draft objects; (2) function calling tools restricted to dossier read/write operations only (no DB write tools), enforcing TEXT-10 write separation; (3) async debounce for regeneration when new messages arrive during pending drafts; (4) the existing `prompt_builder.py` module provides the foundation, needing extension for media descriptions and posts in the dynamic suffix.

**Primary recommendation:** Use `client.responses.create()` with `store=false` for the main agent thread (memory updates with function calling tools), and `client.responses.parse()` with Pydantic structured output for draft generation on the forked thread. Persist thread state locally as JSON. Extend the existing `drafts` table schema to accommodate 4-5 drafts per batch with labels and batch grouping.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| openai | >=1.0.0 | OpenAI Responses API client | Already in project dependencies; `responses.create()` for tool calls, `responses.parse()` for structured output |
| pydantic | >=2.10 | Structured output models (Draft, DraftBatch) | Already bundled with FastAPI; `responses.parse(text_format=Model)` auto-converts Pydantic to JSON schema |
| asyncio (stdlib) | Python 3.11+ | Async agent loop, debounce, task management | Standard library; no additional dependency needed |
| GitPython | >=3.1.46 | Batch git commits for memory updates | Already in project; `git_add_and_commit()` from `memory/git_ops.py` |
| libsql | >=0.1.11 | Database queries for messages, agent state | Already in project; `read_query()` and `update_agent_state()` from `db/queries.py` |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| json (stdlib) | Python 3.11+ | Thread persistence to/from disk | Serialize/deserialize conversation thread JSON files |
| pathlib (stdlib) | Python 3.11+ | File path manipulation for dossier access | Reading media descriptions, managing thread files |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| `store=false` (manual threads) | `store=true` + `previous_response_id` | Server-stored state is simpler API-wise but: (a) sends data to OpenAI servers (privacy concern), (b) still bills all input tokens, (c) has reported 10-20% intermittent 400 errors with streaming+tools, (d) no control over thread lifecycle. Manual management chosen per Phase 1 architecture |
| `responses.parse()` for drafts | `responses.create()` + manual JSON parsing | `parse()` provides auto-Pydantic validation; `create()` requires manual JSON extraction from output_text. `parse()` is cleaner but limited to single input string with instructions (no multi-role input). For draft generation, `create()` with `text.format` parameter may be needed for full prompt control |
| Pydantic structured output | Tool/function calling for drafts | Structured output guarantees schema conformance (100% reliability with strict mode). Function calling could work but adds unnecessary round-trip complexity for a single-shot generation |
| asyncio debounce | Simple polling interval | Debounce is more responsive and avoids wasted work; polling is simpler but generates unnecessary API calls |

**Installation:**
```bash
# No new packages needed -- all dependencies already in pyproject.toml
# openai, pydantic, gitpython, libsql all already installed
```

## Architecture Patterns

### Recommended Project Structure
```
src/
  textingbot/
    agent/                     # NEW: Texting agent module
      __init__.py
      thread_manager.py        # Per-person thread lifecycle (create, load, save, fork)
      agent_loop.py            # Main agent loop: poll -> memory update -> draft generation
      draft_generator.py       # Draft generation with structured output
      memory_updater.py        # Memory update via function calling tools
      tool_definitions.py      # Tool schemas and handlers for dossier operations
      models.py                # Pydantic models: Draft, DraftBatch, DraftSet, MemoryUpdate
      debounce.py              # Async debounce utility for regeneration
    services/
      prompt_builder.py        # EXISTING: extend with media descriptions and posts
    db/
      queries.py               # EXISTING: extend with draft batch queries, message window queries
    memory/
      filesystem.py            # EXISTING: extend with dossier read/write for agent tools
      git_ops.py               # EXISTING: already has batch commit support
```

### Pattern 1: Local Thread Management (TEXT-01)
**What:** Maintain conversation history locally as a Python list of message dicts, persisted to JSON on disk. Each API call sends the full conversation history.
**When to use:** Every interaction with the OpenAI Responses API in this project.
**Why:** Phase 1 architecture mandates `store=false` for privacy. Prompt caching works automatically regardless -- the stable prefix (system instructions + dossiers) gets cached when the first 1024+ tokens match across calls.

```python
# Source: OpenAI Conversation State Guide (manual management with store=false)
# https://platform.openai.com/docs/guides/conversation-state
import json
import os
from openai import OpenAI

class PersonThread:
    """Manages the LLM conversation thread for a single person."""

    def __init__(self, person_slug: str, thread_dir: str):
        self.person_slug = person_slug
        self.thread_path = os.path.join(thread_dir, f"{person_slug}.json")
        self.history: list[dict] = []  # Full conversation history

    def load(self) -> None:
        """Load thread from disk if exists."""
        if os.path.isfile(self.thread_path):
            with open(self.thread_path, "r") as f:
                data = json.load(f)
                self.history = data.get("messages", [])

    def save(self) -> None:
        """Persist thread to disk."""
        os.makedirs(os.path.dirname(self.thread_path), exist_ok=True)
        with open(self.thread_path, "w") as f:
            json.dump({
                "person_slug": self.person_slug,
                "messages": self.history,
            }, f, indent=2)

    def append_user_message(self, content: str) -> None:
        """Append a user message to the thread."""
        self.history.append({"role": "user", "content": content})

    def append_assistant_response(self, response) -> None:
        """Append assistant output items to the thread."""
        for item in response.output:
            self.history.append({"role": item.role, "content": item.content})

    def fork(self) -> list[dict]:
        """Return a copy of current history for draft generation (disposable fork)."""
        return list(self.history)  # Shallow copy is sufficient
```

### Pattern 2: Two-Phase Processing Loop (Memory Update + Draft Generation)
**What:** For each person with new messages: (1) run memory update on the main thread (with function calling tools), then (2) fork the thread and run draft generation (with structured output) on the fork. The fork is discarded after draft extraction.
**When to use:** Every processing cycle for a person with new messages.

```python
# Conceptual flow -- not runnable as-is
async def process_person(person_slug: str, new_messages: list[dict]):
    thread = load_or_create_thread(person_slug)

    # Phase 1: Memory update on main thread
    # Add new messages to thread context
    thread.append_user_message(format_new_messages(new_messages))

    # Call API with memory update tools
    response = client.responses.create(
        model="gpt-5.3-codex",
        input=thread.history,
        tools=MEMORY_UPDATE_TOOLS,  # dossier read/write ONLY
        store=False,
    )

    # Handle tool calls (memory updates)
    await handle_tool_calls(response, thread, person_slug)

    # Phase 2: Draft generation on forked thread
    forked_history = thread.fork()
    forked_history.append({
        "role": "user",
        "content": "Generate 4-5 draft replies..."
    })

    draft_response = client.responses.parse(
        model="gpt-5.3-codex",
        input=forked_history,
        text_format=DraftBatch,
        store=False,
    )

    drafts = draft_response.output_parsed
    save_drafts_to_db(person_slug, drafts)

    # Save main thread (fork is discarded)
    thread.save()
```

### Pattern 3: Structured Output for Draft Generation
**What:** Use Pydantic models with `responses.parse()` or `responses.create()` with `text.format` to get type-safe draft objects from the LLM.
**When to use:** All draft generation calls.

```python
# Source: OpenAI Structured Outputs Guide
# https://platform.openai.com/docs/guides/structured-outputs
from pydantic import BaseModel

class Draft(BaseModel):
    label: str        # e.g., "playful", "short & direct", "detailed"
    content: str      # The actual draft message text
    is_wildcard: bool  # True for the intentionally different draft

class DraftBatch(BaseModel):
    no_reply_recommended: bool  # True if agent detects no reply needed
    no_reply_reason: str | None  # Explanation if no reply recommended
    conversation_stage: str  # "opener", "getting_to_know", "deep_convo", "asking_out", "ongoing"
    drafts: list[Draft]  # 4-5 drafts (empty if no_reply_recommended)

# Using responses.create() with text.format for full prompt control:
response = client.responses.create(
    model="gpt-5.3-codex",
    input=forked_history,
    text={
        "format": {
            "type": "json_schema",
            "name": "draft_batch",
            "schema": DraftBatch.model_json_schema(),
            "strict": True,
        }
    },
    store=False,
)
drafts = DraftBatch.model_validate_json(response.output_text)
```

### Pattern 4: Function Calling Tools for Memory Updates
**What:** Define tools that allow the LLM to read and write dossier files. The agent calls these tools during the memory update phase when it detects noteworthy information in new messages.
**When to use:** Memory update phase of the processing loop.

```python
# Source: OpenAI Function Calling Guide
# https://platform.openai.com/docs/guides/function-calling
import json

MEMORY_UPDATE_TOOLS = [
    {
        "type": "function",
        "name": "read_dossier_file",
        "description": "Read the current content of a person's dossier file.",
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "enum": [
                        "important_facts.md", "short_term_facts.md",
                        "important_dates.md", "personality.md",
                        "preferences.md", "communication_style.md",
                        "specific_communication_style.md"
                    ],
                    "description": "The dossier file to read"
                }
            },
            "required": ["filename"],
            "additionalProperties": False,
        },
        "strict": True,
    },
    {
        "type": "function",
        "name": "write_dossier_file",
        "description": "Replace the full content of a person's dossier file with updated content. "
                       "Include all existing content plus new information. Do not remove existing facts "
                       "unless they are outdated or contradicted.",
        "parameters": {
            "type": "object",
            "properties": {
                "filename": {
                    "type": "string",
                    "enum": [
                        "important_facts.md", "short_term_facts.md",
                        "important_dates.md", "personality.md",
                        "preferences.md", "communication_style.md",
                        "specific_communication_style.md"
                    ],
                    "description": "The dossier file to write"
                },
                "content": {
                    "type": "string",
                    "description": "The complete new content for the file, including section header"
                }
            },
            "required": ["filename", "content"],
            "additionalProperties": False,
        },
        "strict": True,
    },
]

# Tool call handler loop
async def handle_tool_calls(response, thread, person_slug: str, memory_root: str):
    """Process function calls from the LLM response, executing dossier operations."""
    modified_files = []

    while any(item.type == "function_call" for item in response.output):
        # Append assistant output to thread
        for item in response.output:
            thread.history.append({
                "type": item.type,
                "id": getattr(item, "id", None),
                "call_id": getattr(item, "call_id", None),
                "name": getattr(item, "name", None),
                "arguments": getattr(item, "arguments", None),
                "role": getattr(item, "role", None),
                "content": getattr(item, "content", None),
            })

        # Execute each tool call
        for item in response.output:
            if item.type != "function_call":
                continue

            args = json.loads(item.arguments)
            result = execute_tool(item.name, args, person_slug, memory_root)
            if item.name == "write_dossier_file":
                modified_files.append(args["filename"])

            thread.history.append({
                "type": "function_call_output",
                "call_id": item.call_id,
                "output": json.dumps(result),
            })

        # Continue the conversation with tool results
        response = client.responses.create(
            model="gpt-5.3-codex",
            input=thread.history,
            tools=MEMORY_UPDATE_TOOLS,
            store=False,
        )

    # Append final assistant response to thread
    for item in response.output:
        thread.history.append({"role": item.role, "content": item.content})

    return modified_files
```

### Pattern 5: Async Debounce for Draft Regeneration (TEXT-03)
**What:** When new messages arrive while drafts are pending, cancel pending draft generation and wait for a quiet period before regenerating.
**When to use:** Whenever the polling loop detects new messages for a person with pending drafts.

```python
# Source: Adapted from async debounce pattern
# https://gist.github.com/medihack/7af1f98ea468aa7ad00102c7d84c65d8
import asyncio

class DraftDebouncer:
    """Debounces draft regeneration for a single person."""

    def __init__(self, wait_seconds: float = 3.0):
        self.wait_seconds = wait_seconds
        self._task: asyncio.Task | None = None

    async def trigger(self, coro):
        """Trigger draft regeneration with debounce.

        If called again before wait_seconds, the previous pending
        generation is cancelled and the timer resets.
        """
        if self._task and not self._task.done():
            self._task.cancel()

        async def _delayed():
            await asyncio.sleep(self.wait_seconds)
            await coro

        self._task = asyncio.create_task(_delayed())
        return self._task

    @property
    def is_pending(self) -> bool:
        return self._task is not None and not self._task.done()
```

### Pattern 6: Draft Modification Flow
**What:** After user selects a draft, they can request LLM modifications. Each modification call is a minimal prompt with only the selected draft + user instruction.
**When to use:** User-initiated draft modification (Phase 4 will integrate the UI, but the API endpoint is Phase 3).

```python
async def modify_draft(
    selected_draft: str,
    user_instruction: str,
    person_slug: str,
    memory_root: str,
) -> str:
    """Modify a selected draft based on user instructions.

    Uses a lightweight prompt: system instruction + selected draft + modification request.
    No full conversation history needed -- this is a simple transformation.
    """
    response = client.responses.create(
        model="gpt-5.3-codex",
        input=[
            {"role": "developer", "content": (
                "You are a text message editor. The user selected a draft message and wants "
                "you to modify it. Apply the requested changes while preserving the overall "
                "tone and the user's communication style. Return ONLY the modified message text."
            )},
            {"role": "user", "content": f"Draft message:\n{selected_draft}"},
            {"role": "user", "content": f"Modification request: {user_instruction}"},
        ],
        store=False,
    )
    return response.output_text
```

### Anti-Patterns to Avoid
- **Using `store=true` with `previous_response_id`:** Phase 1 architecture mandates `store=false` for privacy (no data sent to OpenAI servers beyond the API call). Even with `store=true`, all previous input tokens are still billed, so there are no token cost savings. Prompt caching works regardless of `store`. Additionally, `previous_response_id` has reported 10-20% failure rates with streaming+tools.
- **Appending draft generation responses to the main thread:** Draft generation is ephemeral. Appending draft artifacts to the conversation thread pollutes context with "here are your draft options" text that is irrelevant to future processing. Use the fork pattern: copy thread, generate drafts on copy, discard copy.
- **Giving the texting agent DB write tools:** TEXT-10 requires strict write separation. The texting agent reads the DB (messages, posts, agent state) and writes ONLY to dossier markdown files and the drafts table. It must never have `insert_message`, `insert_post`, or `insert_media_ref` tools.
- **Generating drafts without first updating memory:** Memory updates must happen first because: (a) the agent needs the latest conversation context to generate relevant drafts, (b) memory updates may change dossier content referenced in draft generation, (c) the two-phase design allows prompt cache reuse between phases.
- **Running the full tool-calling loop for draft generation:** Draft generation is a single-shot structured output call. Using function calling for drafts adds unnecessary round-trip latency. Use structured output (`text.format` or `responses.parse()`) instead.
- **Regenerating drafts on every new message without debounce:** Rapid incoming messages (e.g., a multi-message story) would trigger N separate draft generations. Debounce waits for a quiet period (3-5 seconds recommended) before regenerating, collapsing N triggers into 1 generation.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Draft response parsing | Regex/string parsing of LLM output | Pydantic structured output via `responses.parse()` or `text.format` | 100% schema conformance with strict mode; automatic validation; type-safe Python objects |
| Conversation context management | Storing individual messages separately, reconstructing on each call | Single JSON file per person thread with full history | Simpler persistence; atomic read/write; thread is the authoritative state |
| Debounce for regeneration | Manual timer tracking with flags | asyncio.Task cancellation pattern with `asyncio.sleep()` | Built-in cancellation support; no race conditions; clean async pattern |
| Tool call loop | Custom message routing for function calls | Standard agentic loop: check `item.type == "function_call"`, execute, append `function_call_output`, re-call API | OpenAI's documented pattern; handles parallel tool calls correctly |
| Dossier file I/O | Direct `open()` calls scattered across agent | Centralized tool handlers that use existing `memory/filesystem.py` | Consistent error handling; thread-safe via git lock; single source of truth |
| Draft batch management | Individual draft inserts | Batch insert with shared `batch_id` column | Atomic replacement when regenerating; easy "dismiss all old drafts" query |

**Key insight:** The texting agent is fundamentally an LLM-in-the-loop system where the LLM makes decisions (what to remember, how to draft). The developer's job is to provide the right context (stable prefix + dynamic suffix), the right tools (dossier read/write only), and the right output structure (Pydantic models). The LLM handles the intelligence; the code handles the plumbing.

## Common Pitfalls

### Pitfall 1: Thread History Growing Without Bound
**What goes wrong:** The thread JSON file grows indefinitely as messages accumulate, eventually exceeding the model's context window or causing slow disk I/O.
**Why it happens:** Each processing cycle appends new messages and tool call/response pairs to the thread. The ~100 message sliding window applies to DB queries, but the thread itself accumulates tool interactions.
**How to avoid:** Implement a thread size check before each API call. When the thread exceeds a threshold (e.g., 80% of model context window), trigger the compaction flow described in the Phase 1 architecture doc. For Phase 3, implement a simpler guard: if thread exceeds N items, trim older tool call/response pairs while preserving the most recent messages. Full compaction is Phase 7 (TEXT-08).
**Warning signs:** API calls returning errors about context length; thread JSON files growing to multiple MB.

### Pitfall 2: Tool Call Items Have Different Structure Than Messages
**What goes wrong:** The thread history serialization breaks because function_call and function_call_output items have different fields (type, call_id, name, arguments) than regular messages (role, content).
**Why it happens:** The Responses API uses "Items" not "Messages" -- a function_call is a different type of item with unique fields. Treating all items as `{role, content}` dicts loses critical information.
**How to avoid:** When appending to thread history, preserve the full item structure including `type`, `call_id`, `id`, `name`, `arguments`. When serializing to JSON, include all fields. The `response.output` items provide these fields directly.
**Warning signs:** "Invalid input" errors from the API when replaying thread history; tool results not matched to tool calls.

### Pitfall 3: `responses.parse()` Limitations for Multi-Role Input
**What goes wrong:** `responses.parse()` is designed for single-input-string scenarios and may not support the full multi-role input format (developer + user messages) needed for draft generation with full context.
**Why it happens:** The `parse()` method has a simplified API with `instructions` and `input` (string) parameters, not the full `input` (list of messages) that `create()` supports.
**How to avoid:** Use `responses.create()` with the `text.format` parameter for draft generation, then manually validate the JSON output with Pydantic: `DraftBatch.model_validate_json(response.output_text)`. This gives full prompt control with structured output guarantees. Test which approach works with the actual model at implementation time.
**Warning signs:** `parse()` rejects multi-message input; output parsing fails.

### Pitfall 4: Cache Invalidation When Dossier Files Change
**What goes wrong:** After the memory update phase writes to dossier files, the stable prefix for the draft generation fork would include stale dossier content, reducing draft quality.
**Why it happens:** The stable prefix is built from dossier files on disk. If memory updates change files between prefix construction and draft generation, the prefix is stale.
**How to avoid:** Per Phase 1 architecture: LLM-initiated dossier updates do NOT invalidate the cache. The agent already knows the new information (it just wrote it). The updated content is incorporated on the next full thread rebuild. For draft generation, the agent's context already includes the new messages that triggered the memory update, so it has the information even without re-reading the dossier.
**Warning signs:** Drafts that don't reference facts that were just added to dossier files. This is acceptable for the current cycle; the next cycle will include them.

### Pitfall 5: Race Condition Between Debounce and User Actions
**What goes wrong:** User approves a draft, but a debounced regeneration fires simultaneously, replacing the approved draft with new ones.
**Why it happens:** Debounce timer and user interaction are concurrent async operations with no coordination.
**How to avoid:** When a user takes action on drafts (approve, edit, modify), cancel any pending debounced regeneration for that person. The user's action takes priority. Implement a per-person lock or state flag: `"user_interacting"` blocks regeneration.
**Warning signs:** Approved drafts disappearing; user seeing "drafts updated" notification after already selecting one.

### Pitfall 6: Structured Output Failures with Complex Schemas
**What goes wrong:** The LLM produces JSON that doesn't conform to the Pydantic schema, especially for nested or optional fields.
**Why it happens:** While structured outputs have "100% reliability" with strict mode and supported models, edge cases exist: very long outputs may be truncated, content filters may trigger, or the model may produce valid JSON that fails Pydantic validation due to type coercion differences.
**How to avoid:** Use `strict: True` in the schema definition. Add a try/except around Pydantic validation with a fallback: retry once, then fall back to parsing the raw JSON manually. Log failures for monitoring.
**Warning signs:** `ValidationError` from Pydantic on draft generation responses.

### Pitfall 7: Thread Forking Breaks Prompt Caching
**What goes wrong:** The forked thread for draft generation has a different prefix than the main thread, causing a cache miss.
**Why it happens:** If the fork modifies or appends to the prefix portion of the history, the byte-identical prefix match is broken.
**How to avoid:** The fork only appends to the end of the history (the task instruction). The stable prefix (system instructions + dossiers) remains identical between main thread and fork. The fork shares the same cache because the prefix is the same.
**Warning signs:** `cached_tokens` shows 0 on draft generation calls despite previous memory update call.

## Code Examples

Verified patterns from official sources:

### Pydantic Models for Draft Output

```python
# Draft generation structured output models
from pydantic import BaseModel, Field

class Draft(BaseModel):
    """A single draft message suggestion."""
    label: str = Field(description="Short tag describing the draft's angle, e.g. 'playful', 'short & direct', 'detailed'")
    content: str = Field(description="The draft message text, ready to send")
    is_wildcard: bool = Field(default=False, description="True if this draft intentionally deviates from the user's typical style")

class MultiMessageDraft(BaseModel):
    """A set of messages when replying to multiple distinct topics."""
    messages: list[str] = Field(description="Ordered list of messages to send, one per topic")
    label: str = Field(description="Short tag for this multi-message set")
    is_wildcard: bool = Field(default=False)

class DraftBatch(BaseModel):
    """Complete output of a draft generation cycle for one person."""
    no_reply_recommended: bool = Field(
        default=False,
        description="True if the agent detects the conversation doesn't warrant a reply"
    )
    no_reply_reason: str | None = Field(
        default=None,
        description="Explanation of why no reply is recommended, if applicable"
    )
    conversation_stage: str = Field(
        description="Detected conversation stage: 'opener', 'getting_to_know', 'deep_convo', 'asking_out', 'logistics', 'ongoing'"
    )
    drafts: list[Draft] = Field(
        default_factory=list,
        description="4-5 draft options. Empty if no_reply_recommended is True."
    )
```

### Drafts Table Schema Extension

```sql
-- Extend existing drafts table for Phase 3 requirements
-- Must be run as a migration (schema version 2)

-- Drop and recreate (or ALTER TABLE if migration approach preferred)
-- Phase 3 additions: batch_id, label, is_wildcard, conversation_stage,
-- no_reply_recommended, modification_count

CREATE TABLE IF NOT EXISTS draft_batches (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    conversation_stage TEXT,                  -- detected stage
    no_reply_recommended INTEGER NOT NULL DEFAULT 0,
    no_reply_reason TEXT,
    status TEXT NOT NULL DEFAULT 'active'     -- 'active', 'superseded', 'acted_on'
        CHECK(status IN ('active', 'superseded', 'acted_on')),
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    superseded_at TEXT                        -- when replaced by new batch
);

-- Individual drafts within a batch
CREATE TABLE IF NOT EXISTS drafts_v2 (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    batch_id INTEGER NOT NULL REFERENCES draft_batches(id),
    person_slug TEXT NOT NULL REFERENCES persons(slug),
    label TEXT NOT NULL,                      -- "playful", "short & direct", etc.
    content TEXT NOT NULL,
    is_wildcard INTEGER NOT NULL DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'pending'
        CHECK(status IN ('pending', 'approved', 'edited', 'dismissed', 'sent')),
    modification_count INTEGER NOT NULL DEFAULT 0,  -- tracks modification rounds
    created_at TEXT NOT NULL DEFAULT (datetime('now')),
    resolved_at TEXT
);
CREATE INDEX IF NOT EXISTS idx_drafts_v2_batch ON drafts_v2(batch_id);
CREATE INDEX IF NOT EXISTS idx_drafts_v2_person ON drafts_v2(person_slug, status);
```

### Agent Processing Loop

```python
# Source: Adapted from OpenAI Responses API patterns
# https://platform.openai.com/docs/guides/conversation-state
import asyncio
import json
from datetime import datetime, timezone

from textingbot.db.queries import read_query, update_agent_state
from textingbot.services.prompt_builder import build_stable_prefix

async def agent_processing_cycle(
    db_conn,
    memory_root: str,
    thread_dir: str,
    client,  # OpenAI client
):
    """One full processing cycle: check all persons for new messages, process them."""

    # Get the texting agent's last active timestamp
    rows = read_query(
        db_conn,
        "SELECT last_active_at FROM agent_state WHERE agent_type = 'texting'",
    )
    last_active = rows[0][0] if rows else "1970-01-01T00:00:00"

    # Find persons with new messages since last check
    new_message_persons = read_query(
        db_conn,
        """SELECT DISTINCT person_slug FROM messages
           WHERE timestamp > ? ORDER BY timestamp DESC""",
        (last_active,),
    )

    for (person_slug,) in new_message_persons:
        # Get new messages for this person
        new_messages = read_query(
            db_conn,
            """SELECT content, direction, timestamp, app_name FROM messages
               WHERE person_slug = ? AND timestamp > ?
               ORDER BY timestamp ASC""",
            (person_slug, last_active),
        )

        await process_person(
            person_slug=person_slug,
            new_messages=new_messages,
            db_conn=db_conn,
            memory_root=memory_root,
            thread_dir=thread_dir,
            client=client,
        )

    # Update agent timestamp
    update_agent_state(db_conn, "texting")
```

### Retrieving Media Descriptions for Prompt Context

```python
import os
from pathlib import Path

def get_media_descriptions(memory_root: str, person_slug: str) -> str:
    """Read media file descriptions from the person's medias/ directory.

    Media files follow the naming convention: {date}-{time}-{short-description}
    We include the filenames as descriptions (not the raw images).

    Returns:
        Formatted string of media descriptions, or empty string if none.
    """
    medias_dir = Path(memory_root) / person_slug / "medias"
    if not medias_dir.is_dir():
        return ""

    files = sorted(medias_dir.iterdir())
    if not files:
        return ""

    descriptions = []
    for f in files:
        if f.is_file():
            # Filename IS the description: 2026-02-20-sunset-beach-photo.jpg
            descriptions.append(f"- {f.name}")

    return "\n".join(descriptions)
```

### Including Posts in Dynamic Suffix

```python
def format_posts_context(db_conn, person_slug: str, limit: int = 10) -> str:
    """Fetch recent posts for a person and format for prompt inclusion."""
    posts = read_query(
        db_conn,
        """SELECT app_name, content, media_refs, timestamp FROM posts
           WHERE person_slug = ? ORDER BY timestamp DESC LIMIT ?""",
        (person_slug, limit),
    )

    if not posts:
        return ""

    lines = ["[RECENT POSTS]"]
    for app_name, content, media_refs, timestamp in posts:
        lines.append(f"[{timestamp}] ({app_name}): {content or '(no text)'}")
        if media_refs:
            lines.append(f"  Media: {media_refs}")

    return "\n".join(lines)
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Chat Completions API with `response_format` | Responses API with `text.format` | OpenAI 2025 | Responses API uses different structured output parameter; `response_format` is deprecated for new code |
| `responses.parse()` with `text_format=Model` | `responses.create()` with `text.format.json_schema` | OpenAI SDK ~2025 | `parse()` is simpler for single-input scenarios; `create()` with `text.format` gives full control for multi-message input |
| Manual JSON parsing of LLM output | Pydantic structured outputs with strict mode | OpenAI 2024 | 100% schema conformance; no more "almost-valid JSON" failures |
| Server-stored threads (Assistants API) | Manual local thread management (Responses API) | OpenAI 2025 | Responses API is the recommended path forward; Assistants API threads are deprecated for new projects |
| Single draft generation | Batch structured output with labels | TextingBot design | Type-safe batch with conversation stage detection and no-reply detection built into the schema |

**Deprecated/outdated:**
- **Assistants API threads:** Deprecated in favor of Responses API with manual or `previous_response_id` state management
- **`response_format` parameter:** Replaced by `text.format` in the Responses API
- **`chat.completions.create()`:** Replaced by `responses.create()` for new projects (still supported but not recommended)

## Open Questions

1. **`responses.parse()` vs `responses.create()` with `text.format` for multi-role input**
   - What we know: `responses.parse()` has a simpler API (`instructions` + `input` string + `text_format`); `responses.create()` supports full multi-role input lists with `text.format` dict. Draft generation needs multi-role input (developer + user messages with full thread history).
   - What's unclear: Whether `responses.parse()` supports list-of-messages `input` parameter (the docs show string input only), or whether we must use `responses.create()` with manual Pydantic validation.
   - Recommendation: **Plan for `responses.create()` with `text.format`** as the primary approach. Fall back to `responses.parse()` only if the simpler API is sufficient. Test both during implementation. Confidence: MEDIUM.

2. **Token consumption with full thread replay on each call**
   - What we know: With `store=false`, every API call sends the full conversation history. All input tokens are billed. Prompt caching provides 50-90% discount on the stable prefix portion.
   - What's unclear: For a ~100 message window plus dossier content, total input tokens per call could be 5000-15000. With prompt caching, the cached portion (prefix ~2000 tokens) gets discounted. The remaining ~3000-13000 tokens are full price.
   - Recommendation: Monitor token usage in early testing. If costs are prohibitive, consider: (a) reducing message window, (b) using `store=true` with `previous_response_id` (only new messages billed at full rate, but privacy tradeoff), (c) implementing compaction earlier. Confidence: MEDIUM.

3. **gpt-5.3-codex model availability and structured output support**
   - What we know: OpenAI docs reference "gpt-5-codex" and "gpt-5.2" as available models. User specification is "GPT-5.3-codex" (from REQUIREMENTS.md TEXT-01). Structured outputs require specific model versions.
   - What's unclear: Whether gpt-5.3-codex is a valid model string. Extended prompt caching (24h) is documented for gpt-5-codex.
   - Recommendation: Use a model string that works at implementation time. The codebase should use a config variable (`settings.openai_model`) rather than hardcoding the model name, allowing easy switching. Confidence: MEDIUM.

4. **Thread persistence across application restarts**
   - What we know: STATE.md flags "Responses API previous_response_id persistence across restarts needs validation (Phase 3)." Since we use `store=false` with manual local threads, this concern is moot -- thread state is persisted to JSON on disk and loaded on restart.
   - What's unclear: Whether the prompt cache is warm after restart. After restart, the first API call for each person will be a cache miss; subsequent calls will cache.
   - Recommendation: Accept cold cache on restart. The cost of one cache miss per person per restart is negligible. Confidence: HIGH.

5. **Function call items serialization for thread persistence**
   - What we know: The Responses API returns items with various types (message, function_call, function_call_output) with different field structures. These must be serialized to JSON for disk persistence and deserialized back for API replay.
   - What's unclear: The exact field structure of each item type and whether the `openai` SDK provides serialization helpers (`to_dict()`, `model_dump()`).
   - Recommendation: Test serialization during implementation. Use `item.model_dump()` if available, otherwise manually extract fields. Log the raw response structure during development to document the exact format. Confidence: MEDIUM.

## Sources

### Primary (HIGH confidence)
- [OpenAI Conversation State Guide](https://platform.openai.com/docs/guides/conversation-state) - Manual context management with `store=false`, `previous_response_id` chaining, conversation forking
- [OpenAI Function Calling Guide](https://platform.openai.com/docs/guides/function-calling) - Tool definition schema, agentic loop pattern, function_call_output format
- [OpenAI Structured Outputs Guide](https://platform.openai.com/docs/guides/structured-outputs) - `text.format` parameter, JSON schema strict mode, Pydantic integration, `responses.parse()`
- [OpenAI Prompt Caching Guide](https://developers.openai.com/api/docs/guides/prompt-caching) - Automatic caching, 1024-token minimum, `prompt_cache_key`, extended 24h retention, store-independent caching
- [OpenAI Responses vs Chat Completions](https://platform.openai.com/docs/guides/responses-vs-chat-completions) - `previous_response_id` for forking, items vs messages, migration patterns
- [OpenAI Migrate to Responses API](https://developers.openai.com/api/docs/guides/migrate-to-responses) - Input format, function tool definition, text.format for structured output

### Secondary (MEDIUM confidence)
- [OpenAI Community: Prompt Caching with Responses API](https://community.openai.com/t/respones-api-how-does-prompt-caching-work-and-its-cost-implications/1306660) - Confirmed `store` parameter does not affect prompt caching; caching is automatic based on prefix matching
- [OpenAI Community: previous_response_id reliability](https://community.openai.com/t/responses-previous-response-id-reliable/1362365) - Reports of 10-20% intermittent 400 errors with streaming+tools when using `previous_response_id`
- [OpenAI Community: Pydantic with Responses API](https://community.openai.com/t/pydantic-model-responses-api/1147202) - Confirmed `responses.parse()` works with `text_format=PydanticModel`; `output_parsed` for accessing result
- [Async debounce pattern](https://gist.github.com/medihack/7af1f98ea468aa7ad00102c7d84c65d8) - asyncio.Task cancellation pattern for debounce

### Tertiary (LOW confidence)
- gpt-5.3-codex model availability -- user specified this model but OpenAI docs reference gpt-5-codex and gpt-5.2. Exact model string needs validation at implementation time
- `responses.parse()` multi-role input support -- documentation shows string input only; multi-message input support unconfirmed

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - All libraries already in project; OpenAI SDK patterns verified against official docs
- Architecture (two-phase loop): HIGH - Follows established patterns from OpenAI function calling docs + project's Phase 1 architecture
- Architecture (thread forking): HIGH - Simple list copy + append; no complex state management
- Structured output: MEDIUM - `responses.parse()` vs `create()` with `text.format` needs implementation-time validation
- Debounce/regeneration: HIGH - Standard asyncio patterns; well-understood concurrency model
- Pitfalls: HIGH - Based on documented API behaviors, community reports, and Phase 1 established patterns
- Draft schema: HIGH - Straightforward SQL extension of existing schema

**Research date:** 2026-02-23
**Valid until:** 2026-03-23 (30 days -- OpenAI APIs are stable; structured output patterns well-established)
