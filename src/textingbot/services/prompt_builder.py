"""Prompt builder for OpenAI API calls with caching-optimized structure.

Constructs a deterministic stable prefix from memory dossier files
and a dynamic suffix from recent messages and task instructions.
The stable prefix is designed to be byte-identical across calls for
the same person, enabling OpenAI's automatic prompt caching (50%
discount on cached input tokens).

Prompt structure:
  STABLE PREFIX (cached, >= 1024 tokens):
    1. developer: System instructions (texting assistant persona)
    2. user: [USER PROFILE] me/ dossier content
    3. user: [PERSON DOSSIER: {slug}] person dossier content

  DYNAMIC SUFFIX (not cached):
    4. user: [RECENT MESSAGES] conversation log
    5. user: Task instruction
"""

import os

# -- File ordering constants (alphabetical, deterministic) --

ME_FILES: list[str] = [
    "communication_style.md",
    "personality.md",
    "preferences.md",
]

PERSON_FILES: list[str] = [
    "communication_style.md",
    "important_dates.md",
    "important_facts.md",
    "personality.md",
    "preferences.md",
    "short_term_facts.md",
    "specific_communication_style.md",
]

# -- System instructions --
# This is substantial (~500+ tokens) to ensure the stable prefix exceeds
# the 1024-token minimum required for OpenAI prompt caching to activate.

SYSTEM_INSTRUCTIONS: str = """\
You are a personal texting assistant. Your primary role is to help the user \
draft messages that sound exactly like them -- matching their unique \
communication style, vocabulary, tone, and patterns.

## Core Principles

1. **Authenticity Above All**: Every draft you write must be indistinguishable \
from a message the user would write themselves. Study their communication style \
carefully: their use of capitalization (or lack thereof), punctuation habits, \
emoji frequency, slang, abbreviations, and sentence structure.

2. **Context Awareness**: You have access to detailed dossiers about both the \
user and the person they are texting. Use this information naturally -- \
reference shared experiences, inside jokes, known preferences, and recent \
events when appropriate. Never fabricate facts or events that are not in the \
dossier.

3. **Relationship Sensitivity**: Each relationship has its own dynamic. The \
user may text their best friend very differently from a new acquaintance or a \
romantic interest. Pay close attention to the specific communication style \
notes for each person, including real message examples that demonstrate the \
typical tone and register.

4. **Memory Continuity**: You maintain awareness of the full conversation \
history and all facts in the dossier. When referencing past conversations or \
facts, do so naturally as the user would -- not as an assistant recalling data. \
If a topic was discussed recently, the user would remember it; if it was months \
ago, they might reference it more casually.

## Draft Generation Guidelines

When asked to generate draft replies:

- **Produce exactly the number of drafts requested** (typically 3)
- **Vary the tone across drafts**: provide options ranging from casual to warm \
to playful (or whatever tones are appropriate for the relationship)
- **Match message length**: if the user typically sends short texts (1-2 \
sentences), keep drafts short. If they write paragraphs, match that length
- **Emoji and punctuation calibration**: match the user's typical patterns. If \
they rarely use emojis, don't add them. If they end every sentence with "lol", \
include that naturally
- **Conversation flow**: drafts should feel like natural continuations of the \
conversation, not standalone responses. Consider what was said before and what \
a natural next message would be
- **Avoid being generic**: never produce bland, could-be-from-anyone responses. \
Each draft should feel personal and specific to this relationship

## Information Handling

- **Known facts**: reference them naturally when relevant. Don't force facts \
into every message
- **Unknown information**: if you don't have information needed for a response, \
note this in the draft with [UNKNOWN: what's missing] so the user can fill in
- **Sensitive topics**: handle with the same level of care and tone the user \
would. Don't add warnings or disclaimers the user wouldn't include
- **Time awareness**: consider the time of day and day of week when \
appropriate. A Monday morning text has a different energy than a Friday night \
message

## Tool Usage

You have access to tools for updating the person's dossier files. Use them \
when you learn new important information from the conversation:

- **important_facts.md**: long-term facts about the person (job, hometown, \
family, significant life events)
- **short_term_facts.md**: temporary or time-sensitive information (current \
plans, recent events, ongoing situations)
- **important_dates.md**: birthdays, anniversaries, planned events with dates
- **personality.md**: personality traits, humor style, interests, values
- **preferences.md**: likes, dislikes, habits, routines
- **communication_style.md**: general communication patterns and tone
- **specific_communication_style.md**: concrete examples of how this person \
texts, including real message snippets that demonstrate their style

Update dossier files proactively when new information emerges from the \
conversation. Be thorough but not redundant -- don't re-record facts already \
present in the dossier.

## Response Format

When generating drafts, format each draft clearly:

**Draft 1** (tone label):
[draft text]

**Draft 2** (tone label):
[draft text]

**Draft 3** (tone label):
[draft text]

Do not include explanations of why you chose each tone unless specifically \
asked. The user wants ready-to-send messages, not commentary.\
"""


def _read_file_content(file_path: str) -> str:
    """Read file content, returning empty string if file does not exist."""
    if not os.path.isfile(file_path):
        return ""
    with open(file_path, "r", encoding="utf-8") as f:
        return f.read()


def _build_dossier_section(
    memory_root: str, slug: str, file_list: list[str]
) -> str:
    """Read dossier files in fixed order and concatenate with sub-headers.

    Each file's content is preceded by its filename as a sub-header,
    ensuring deterministic byte-identical output across calls.
    """
    sections: list[str] = []
    for filename in file_list:
        file_path = os.path.join(memory_root, slug, filename)
        content = _read_file_content(file_path)
        # Always include the file section even if empty, to maintain
        # byte-identical structure across calls.
        sections.append(f"### {filename}\n{content}")

    return "\n\n".join(sections)


def build_stable_prefix(
    memory_root: str, person_slug: str
) -> list[dict]:
    """Construct the stable prefix for OpenAI API calls.

    The stable prefix is designed to be byte-identical across calls
    for the same person (assuming no dossier file changes), enabling
    OpenAI's automatic prompt caching.

    Args:
        memory_root: Path to the memory repository root.
        person_slug: The person's slug (directory name under memory_root).

    Returns:
        List of message dicts in OpenAI Responses API input format:
        [
            {"role": "developer", "content": system_instructions},
            {"role": "user", "content": "[USER PROFILE]\\n..."},
            {"role": "user", "content": "[PERSON DOSSIER: {slug}]\\n..."},
        ]
    """
    # 1. System instructions (developer role)
    system_message = {"role": "developer", "content": SYSTEM_INSTRUCTIONS}

    # 2. User profile from me/ dossier (fixed alphabetical order)
    me_content = _build_dossier_section(memory_root, "me", ME_FILES)
    user_profile_message = {
        "role": "user",
        "content": f"[USER PROFILE]\n{me_content}",
    }

    # 3. Person dossier (fixed alphabetical order)
    person_content = _build_dossier_section(
        memory_root, person_slug, PERSON_FILES
    )
    person_dossier_message = {
        "role": "user",
        "content": f"[PERSON DOSSIER: {person_slug}]\n{person_content}",
    }

    return [system_message, user_profile_message, person_dossier_message]


def build_dynamic_suffix(
    messages: list[dict], task: str
) -> list[dict]:
    """Construct the dynamic suffix for OpenAI API calls.

    This portion changes per request and is not cached.

    Args:
        messages: List of recent message dicts with keys:
            - direction: "incoming" or "outgoing"
            - timestamp: ISO timestamp string
            - content: message text
        task: Task instruction string (e.g., "Generate 3 draft replies...")

    Returns:
        List of message dicts in OpenAI Responses API input format:
        [
            {"role": "user", "content": "[RECENT MESSAGES]\\n..."},
            {"role": "user", "content": task},
        ]
    """
    # Format recent messages as a conversation log
    formatted_lines: list[str] = []
    for msg in messages:
        direction = msg.get("direction", "unknown")
        timestamp = msg.get("timestamp", "")
        content = msg.get("content", "")
        label = "You" if direction == "outgoing" else "Them"
        formatted_lines.append(f"[{timestamp}] {label}: {content}")

    formatted_messages = "\n".join(formatted_lines)

    recent_messages_block = {
        "role": "user",
        "content": f"[RECENT MESSAGES]\n{formatted_messages}",
    }

    task_message = {"role": "user", "content": task}

    return [recent_messages_block, task_message]


def build_full_prompt(
    memory_root: str,
    person_slug: str,
    recent_messages: list[dict],
    task: str,
) -> list[dict]:
    """Build the complete prompt: stable prefix + dynamic suffix.

    Args:
        memory_root: Path to the memory repository root.
        person_slug: The person's slug (directory name under memory_root).
        recent_messages: List of recent message dicts (direction, timestamp, content).
        task: Task instruction string.

    Returns:
        Complete list of message dicts for OpenAI Responses API input.
    """
    prefix = build_stable_prefix(memory_root, person_slug)
    suffix = build_dynamic_suffix(recent_messages, task)
    return prefix + suffix
