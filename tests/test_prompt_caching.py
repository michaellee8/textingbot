"""Tests for prompt caching architecture.

Offline tests (no API key needed):
- test_prompt_prefix_deterministic: stable prefix is byte-identical across calls
- test_prompt_prefix_minimum_tokens: prefix exceeds 1024-token minimum
- test_build_full_prompt_structure: full prompt has correct message structure

Live validation test (requires TEXTINGBOT_OPENAI_API_KEY):
- test_prompt_caching_validates: cached_tokens > 0 on second API call
"""

import json
import os
import time

import pytest

from textingbot.services.prompt_builder import (
    build_dynamic_suffix,
    build_full_prompt,
    build_stable_prefix,
)

# -- Realistic dossier content for testing --
# These must be substantial enough that the total prefix exceeds 1024 tokens.

ME_COMMUNICATION_STYLE = """\
# Communication Style

I tend to text in a pretty casual way. I rarely use proper capitalization unless
I'm being sarcastic or emphasizing something. I use "lol" and "haha" frequently
but almost never use "lmao" or "rofl". My messages are usually short -- one to
three sentences max. I use ellipses a lot when I'm thinking or trailing off.

I almost never use exclamation marks with close friends but will use them with
newer acquaintances to seem more engaged. I prefer sending multiple short
messages rather than one long paragraph. I use emojis sparingly -- maybe a
thumbs up or a laughing face, but never the heart eyes or overly enthusiastic
ones unless I'm being ironic.

When I'm excited about something I'll send several messages in a row without
waiting for a response. When I'm annoyed or upset I get more formal and start
using periods at the end of my sentences.
"""

ME_PERSONALITY = """\
# Personality

I'm generally pretty laid back and go with the flow. I have a dry sense of
humor and love deadpan delivery. I'm into hiking, cooking, and playing guitar.
I work as a software engineer and sometimes geek out about tech stuff but try
not to be too much about it in casual conversation.

I'm an introvert who recharges alone but genuinely enjoys hanging out with
close friends. I tend to be the one who plans things but in a low-key way --
suggesting rather than organizing. I value directness and prefer when people
just say what they mean rather than hinting.

I have strong opinions about food (I think pineapple on pizza is great and
will defend this position) and music (mostly indie rock and jazz) but I'm
open-minded about most other things.
"""

ME_PREFERENCES = """\
# Preferences

- I prefer texting over calling
- I usually respond within an hour but don't expect the same from others
- I like making plans at least a day in advance
- I'd rather suggest two options than ask an open-ended "what do you want to do"
- I always acknowledge messages even if I can't respond properly yet (usually a quick "noted" or thumbs up)
- I don't like good morning/good night texts unless we're very close
- I prefer sharing memes and links over just describing something
"""

PERSON_COMMUNICATION_STYLE = """\
# Communication Style

Sarah texts in full sentences with proper grammar most of the time. She uses
lots of exclamation marks and emojis -- especially the heart emoji, the
laughing-crying emoji, and the sparkle emoji. She sends voice messages
sometimes when she's walking somewhere.

She tends to double-text and doesn't mind if I take a while to respond. She
uses "omg" and "literally" a lot. She capitalizes entire words for emphasis
(like "SO" or "AMAZING"). Her messages are usually medium length -- 2-4
sentences.
"""

PERSON_IMPORTANT_DATES = """\
# Important Dates

- Birthday: March 15
- Started her new job: January 2026
- Trip to Japan planned: April 2026
- Our first hangout: October 2025 at the coffee shop on Main St
"""

PERSON_IMPORTANT_FACTS = """\
# Important Facts

Sarah works as a product designer at a tech startup in downtown. She moved
here from Portland about two years ago. She has a golden retriever named Biscuit
who she talks about constantly. She's vegetarian but not preachy about it. She
grew up in a small town in Oregon and has two younger siblings.

She went to art school (RISD) and originally wanted to be an illustrator before
pivoting to UX design. She still draws in her spare time and has an Instagram
for her art. She's really into specialty coffee and knows way too much about
pour-over techniques.

She ran a half marathon last fall and is training for a full marathon. She
listens to a lot of indie pop and Taylor Swift (her "guilty pleasure" even
though she's not guilty about it at all). She's allergic to cats, which is
ironic because she loves them.
"""

PERSON_PERSONALITY = """\
# Personality

Sarah is outgoing and energetic. She's the kind of person who knows everyone
at a party and remembers details about people she's only met once. She's
optimistic almost to a fault -- always sees the bright side. She can be a
little scattered and forgetful about logistics (she's shown up to the wrong
restaurant before) but she's very emotionally perceptive.

She's creative and always working on some side project -- currently it's
pottery. She tends to pick up hobbies intensely for 3-6 months and then
move on to something new, but design and running have been constants.

She values experiences over things and would rather spend money on travel
or a great meal than buying stuff. She's a morning person and usually
texts early.
"""

PERSON_PREFERENCES = """\
# Preferences

- Loves trying new restaurants, especially Thai and Japanese food
- Prefers outdoor activities (hiking, running, beach) over indoor
- Always down for a coffee catch-up, prefers small groups to big gatherings
- Watches a lot of design YouTube channels and documentaries
- Doesn't drink alcohol but enjoys mocktails and fancy tea
- Prefers specific plans over vague "let's hang out sometime"
"""

PERSON_SHORT_TERM_FACTS = """\
# Short Term Facts

- Currently stressed about a big product launch at work (due end of February)
- Just adopted a second dog, a rescue named Mochi
- Taking a pottery class on Tuesday evenings
- Her roommate is moving out next month, she's looking for a new one
- She's been talking about wanting to try rock climbing
"""

PERSON_SPECIFIC_COMMUNICATION_STYLE = """\
# Specific Communication Style

Examples of how Sarah typically texts:

"omg you will NOT believe what happened at work today!!"

"haha okay that's actually hilarious though"

"wait wait wait... are you serious rn?? that's SO cool!"

"Biscuit literally stole my sandwich off the counter I can't with this dog"

"okay so I was thinking... maybe we could check out that new ramen place on Saturday? I heard it's amazing"

"YES absolutely!! what time works for you?"

She often starts conversations by sharing something that happened to her, then
pivots to asking about me. She uses reaction messages (just an emoji response)
when she thinks something is funny but doesn't have much to add.
"""


def _create_test_memory(tmp_path):
    """Create a realistic memory directory structure for testing."""
    memory_root = str(tmp_path / "memory")

    # Create me/ dossier
    me_dir = os.path.join(memory_root, "me")
    os.makedirs(me_dir)
    _write(me_dir, "communication_style.md", ME_COMMUNICATION_STYLE)
    _write(me_dir, "personality.md", ME_PERSONALITY)
    _write(me_dir, "preferences.md", ME_PREFERENCES)

    # Create sarah/ dossier
    sarah_dir = os.path.join(memory_root, "sarah")
    os.makedirs(sarah_dir)
    _write(sarah_dir, "communication_style.md", PERSON_COMMUNICATION_STYLE)
    _write(sarah_dir, "important_dates.md", PERSON_IMPORTANT_DATES)
    _write(sarah_dir, "important_facts.md", PERSON_IMPORTANT_FACTS)
    _write(sarah_dir, "personality.md", PERSON_PERSONALITY)
    _write(sarah_dir, "preferences.md", PERSON_PREFERENCES)
    _write(sarah_dir, "short_term_facts.md", PERSON_SHORT_TERM_FACTS)
    _write(
        sarah_dir,
        "specific_communication_style.md",
        PERSON_SPECIFIC_COMMUNICATION_STYLE,
    )

    return memory_root


def _write(directory: str, filename: str, content: str):
    """Write content to a file in the given directory."""
    with open(os.path.join(directory, filename), "w") as f:
        f.write(content)


# -- Offline Tests (no API key needed) --


def test_prompt_prefix_deterministic(tmp_path):
    """Stable prefix must be byte-identical across two calls."""
    memory_root = _create_test_memory(tmp_path)

    prefix1 = build_stable_prefix(memory_root, "sarah")
    prefix2 = build_stable_prefix(memory_root, "sarah")

    # Serialize to JSON for byte-level comparison
    json1 = json.dumps(prefix1, ensure_ascii=False, sort_keys=True)
    json2 = json.dumps(prefix2, ensure_ascii=False, sort_keys=True)

    assert json1 == json2, (
        "Stable prefix is not deterministic across calls. "
        "Diff would indicate non-deterministic file reading or formatting."
    )


def test_prompt_prefix_minimum_tokens(tmp_path):
    """Stable prefix must exceed 1024 tokens for caching to activate."""
    memory_root = _create_test_memory(tmp_path)

    prefix = build_stable_prefix(memory_root, "sarah")

    # Concatenate all content for rough token estimation
    total_text = " ".join(msg["content"] for msg in prefix)

    # Rough estimate: ~4 characters per token for English text
    estimated_tokens = len(total_text) / 4

    assert estimated_tokens >= 1024, (
        f"Stable prefix estimated at {estimated_tokens:.0f} tokens, "
        f"but OpenAI requires >= 1024 tokens for prompt caching. "
        f"Total characters: {len(total_text)}"
    )


def test_build_full_prompt_structure(tmp_path):
    """Full prompt has correct structure: 3 prefix + 2 suffix messages."""
    memory_root = _create_test_memory(tmp_path)

    recent_messages = [
        {
            "direction": "incoming",
            "timestamp": "2026-02-22T10:00:00Z",
            "content": "Hey! How's your Saturday going?",
        },
        {
            "direction": "outgoing",
            "timestamp": "2026-02-22T10:05:00Z",
            "content": "pretty chill so far, just made coffee. you?",
        },
        {
            "direction": "incoming",
            "timestamp": "2026-02-22T10:06:00Z",
            "content": "omg I just got back from a run and Biscuit literally "
            "tried to steal my water bottle haha",
        },
    ]
    task = "Generate 3 draft replies with different tones."

    prompt = build_full_prompt(memory_root, "sarah", recent_messages, task)

    # Total: 3 (prefix) + 2 (suffix) = 5 messages
    assert len(prompt) == 5, f"Expected 5 messages, got {len(prompt)}"

    # First 3 are stable prefix
    assert prompt[0]["role"] == "developer", "First message must be developer role"
    assert prompt[1]["role"] == "user", "Second message must be user role"
    assert prompt[1]["content"].startswith("[USER PROFILE]"), (
        "Second message must start with [USER PROFILE]"
    )
    assert prompt[2]["role"] == "user", "Third message must be user role"
    assert prompt[2]["content"].startswith("[PERSON DOSSIER: sarah]"), (
        "Third message must start with [PERSON DOSSIER: sarah]"
    )

    # Last 2 are dynamic suffix
    assert prompt[3]["role"] == "user", "Fourth message must be user role"
    assert prompt[3]["content"].startswith("[RECENT MESSAGES]"), (
        "Fourth message must start with [RECENT MESSAGES]"
    )
    assert "Biscuit" in prompt[3]["content"], (
        "Recent messages should contain the actual message content"
    )
    assert prompt[4]["role"] == "user", "Fifth message must be user role"
    assert prompt[4]["content"] == task, "Fifth message must be the task instruction"


# -- Live Validation Test (requires OpenAI API key) --


@pytest.mark.skipif(
    not os.environ.get("TEXTINGBOT_OPENAI_API_KEY"),
    reason="Requires OpenAI API key (set TEXTINGBOT_OPENAI_API_KEY)",
)
def test_prompt_caching_validates(tmp_path):
    """Validate that OpenAI prompt caching returns cached_tokens > 0.

    This test makes two real API calls with the same stable prefix
    but different dynamic suffixes. The second call should show
    cached_tokens > 0, confirming the prompt caching architecture works.

    Uses gpt-4o-mini for cost-effective validation -- the caching
    mechanism works the same across all models that support it.
    """
    from openai import OpenAI

    client = OpenAI(api_key=os.environ["TEXTINGBOT_OPENAI_API_KEY"])

    memory_root = _create_test_memory(tmp_path)
    stable_prefix = build_stable_prefix(memory_root, "sarah")

    # Dynamic suffix 1
    dynamic_suffix_1 = build_dynamic_suffix(
        messages=[
            {
                "direction": "incoming",
                "timestamp": "2026-02-22T10:00:00Z",
                "content": "Hey! How's your Saturday going?",
            },
        ],
        task="Generate 3 draft replies with different tones.",
    )

    # First API call: primes the cache
    response1 = client.responses.create(
        model="gpt-4o-mini",
        input=stable_prefix + dynamic_suffix_1,
        store=False,
    )
    cached_tokens_1 = response1.usage.prompt_tokens_details.cached_tokens
    print(f"\nFirst call cached_tokens: {cached_tokens_1}")

    # Wait for cache propagation
    time.sleep(3)

    # Dynamic suffix 2 (different content, same prefix)
    dynamic_suffix_2 = build_dynamic_suffix(
        messages=[
            {
                "direction": "incoming",
                "timestamp": "2026-02-22T14:00:00Z",
                "content": "What are you up to tonight? Want to check out "
                "that new ramen place?",
            },
        ],
        task="Generate 3 draft replies with different tones.",
    )

    # Second API call: should hit cache for the stable prefix
    response2 = client.responses.create(
        model="gpt-4o-mini",
        input=stable_prefix + dynamic_suffix_2,
        store=False,
    )
    cached_tokens_2 = response2.usage.prompt_tokens_details.cached_tokens
    print(f"Second call cached_tokens: {cached_tokens_2}")

    assert cached_tokens_2 > 0, (
        f"Prompt caching failed: cached_tokens={cached_tokens_2} on second call. "
        f"First call cached_tokens={cached_tokens_1}. "
        f"Ensure stable prefix exceeds 1024 tokens and is byte-identical."
    )
    print(
        f"Prompt caching validated: {cached_tokens_2} tokens cached on second call "
        f"(first call: {cached_tokens_1})"
    )
