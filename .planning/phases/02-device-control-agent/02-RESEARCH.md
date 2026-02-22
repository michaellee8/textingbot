# Phase 2: Device Control Agent - Research

**Researched:** 2026-02-22
**Domain:** Android device automation via DroidRun/ADB, accessibility tree parsing, app-specific navigation, stealth interaction, persistent agent operation
**Confidence:** HIGH

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- 7 apps total: Instagram, Tinder, Bumble, Hinge, WhatsApp, Facebook Messenger, Telegram
- iMessage/SMS dropped from scope; Telegram added
- Reference implementation: Instagram DMs first
- Rollout order: Instagram -> Tinder -> Bumble -> Hinge -> WhatsApp -> Facebook Messenger -> Telegram
- Tinder is the primary dating app
- All 7 App Cards must be authored AND tested/verified in this phase -- no untested cards shipped
- 1-on-1 conversations only -- no group chat support
- Phone is dedicated to the bot when running (not a shared-use device)
- Dating apps: extract messages AND full profiles (bio, prompts, photos, interests, distance)
- Re-check profiles periodically to catch updates
- Full message history extraction on first encounter (scroll back and capture everything)
- Capture all available metadata: read receipts, typing indicators, reactions/likes, timestamps
- Messaging apps: extract messages + profile picture + status/about text
- Full message history extraction on first encounter
- Instagram: extract DMs + posts + stories from people you're DMing
- Download photos AND generate text descriptions (LLM vision)
- Photos stored in per-person media directories
- Descriptions stored for LLM context (texting agent can reference without seeing the image)
- Moderate stealth -- reasonable stealth without major speed sacrifice
- Always human-like interaction timing (no fast mode, even for bulk operations)
- Bezier curve swipes, word-by-word typing with random delays, randomized tap coordinates
- Simulate occasional typos and corrections when typing messages
- Randomized app check order each cycle (not fixed rotation)
- Variable polling frequency -- more frequent during active hours, less at night
- Agent runs anytime (no restricted hours)
- Just wait between cycles -- no idle behavior simulation
- If an app flags the agent: stop that app, continue others, alert user
- Runs 24/7 as a persistent background agent
- Manual pause switch -- when paused, bot does not interact with phone at all
- Polling interval: 1-5 minutes between full app check cycles
- Apps/conversations with recent activity get checked first (priority by recency)
- Sequential app processing -- one app at a time (inherent ADB limitation)
- ADB reconnection: retry indefinitely on connection drop
- App crash recovery: automatically reopen crashed apps, but do not reboot the phone
- Detailed activity log visible in the web UI
- Notifications: web UI + push notifications for critical events

### Claude's Discretion
- Exact polling interval within 1-5 minute range
- Profile re-check frequency (daily, every few days, etc.)
- How to handle photos with no useful visual content
- Activity log retention policy
- Exact reconnection backoff strategy
- Push notification delivery mechanism (until Phase 5 frontend exists)

### Deferred Ideas (OUT OF SCOPE)
- iMessage/SMS support -- revisit if needed, requires Mac relay or different approach
- Group chat monitoring -- could be its own phase if needed later
- User-configurable priority per conversation/app -- could enhance the priority system later
- Scheduled operating windows -- currently runs 24/7, but scheduled mode could be added
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|-----------------|
| DEVC-01 | Device control agent reads new messages from any allowed Android app via droidrun/ADB accessibility tree | DroidRun DroidAgent with structured output + custom tools; accessibility tree via Portal app; direct mode for simple extraction tasks |
| DEVC-02 | Device control agent extracts and stores messages into libSQL database with person slug association | Custom tools injected into DroidAgent that call existing `insert_message`, `insert_post`, `insert_media_ref` functions from Phase 1 queries.py |
| DEVC-04 | Device control agent extracts posts and profile data from dating/social apps and stores in database | App Cards guide agent through profile navigation; structured output models for profile data extraction; ScripterAgent for data processing |
| DEVC-05 | Device control agent extracts media (photos) from conversations and profiles into append-only per-person media directory | Screenshot + vision API for photo capture; media stored via filesystem.py; LLM vision (gpt-4.1-mini) generates text descriptions |
| DEVC-06 | Programmatic app allowlist blocks agent from interacting with non-allowed apps | Wrapper layer checks `current_package_name` from DroidAgentState against allowlist before every action cycle; database table for allowed apps |
| DEVC-07 | StealthDriver enabled for human-like behavior | DroidRun StealthDriver wraps AndroidDriver with Bezier swipes + word-by-word typing; StealthUIState randomizes tap coordinates; additional typo simulation layer needed |
| DEVC-08 | App Cards authored for initial target apps | 7 App Cards (Instagram, Tinder, Bumble, Hinge, WhatsApp, Facebook Messenger, Telegram) with navigation guides, UI patterns, extraction strategies |
| DEVC-09 | ADB health monitoring with automatic reconnection | Custom wrapper around DroidRun driver; async_adbutils track_devices() for connection events; exponential backoff reconnection loop |
| DEVC-10 | Device control agent marks new messages as available for texting agent to respond | update_agent_state() from queries.py updates device_control last_active_at; new messages have created_at > texting agent's last_active_at |
</phase_requirements>

## Summary

Phase 2 builds the device control agent -- a persistent 24/7 process that connects to an Android phone via ADB, navigates 7 target apps, extracts messages/profiles/media, and stores everything in the libSQL database established in Phase 1. The core technology is DroidRun v0.5, an MIT-licensed Python framework that provides LLM-driven Android UI automation via ADB and the Portal accessibility app.

DroidRun is architecturally designed for single-run task completion (run agent with a goal, get a result, exit). The primary engineering challenge of Phase 2 is wrapping DroidRun's single-task DroidAgent in a persistent polling loop that runs 24/7, with ADB health monitoring, automatic reconnection, app crash recovery, and stealth timing. This requires building an agent orchestrator that instantiates short-lived DroidAgent tasks (e.g., "extract new messages from Instagram DMs") within a long-running async event loop.

The second major challenge is authoring and testing 7 App Cards. Each app has different UI patterns for navigating to conversations, reading messages, viewing profiles, and extracting media. App Cards are markdown instruction files that teach the LLM agent how to navigate each app's specific UI. Every card must be authored and verified against a real device with real app instances -- there is no way to validate these without physical testing.

**Primary recommendation:** Use DroidRun v0.5 with reasoning mode (ManagerAgent + ExecutorAgent) for complex extraction tasks and direct mode (FastAgent) for simple navigation. Wrap each task cycle in a persistent async loop with `async_adbutils` for connection monitoring. Use OpenAI gpt-4.1-mini via the Responses API for photo descriptions (vision). Build App Cards iteratively -- start with Instagram as the reference implementation, then adapt patterns to other apps.

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| droidrun | 0.5.x | Android device automation framework | MIT-licensed, LLM-driven UI automation via accessibility tree, App Cards system, StealthDriver, structured output extraction |
| async_adbutils | latest | Async ADB device communication | Used internally by DroidRun; provides track_devices() for connection monitoring, async device operations |
| llama-index | 0.14.4 | LLM orchestration (DroidRun dependency) | DroidRun's agent system built on LlamaIndex workflows; required for agent execution |
| openai | latest | Vision API for photo descriptions | Responses API with gpt-4.1-mini for describing extracted photos; base64 image input |
| httpx | 0.27+ | HTTP client for Portal TCP communication | DroidRun dependency; Portal app HTTP API communication |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| Pillow | latest | Image processing for screenshots | Cropping, resizing extracted photos before vision API calls; reducing API costs with smaller images |

### Alternatives Considered
| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| DroidRun reasoning mode | DroidRun direct mode only | Direct mode is faster but worse at complex multi-step extraction; reasoning mode with App Cards is more reliable for navigation |
| gpt-4.1-mini for vision | gpt-4.1 for vision | gpt-4.1 is more capable but significantly more expensive; gpt-4.1-mini is sufficient for photo descriptions |
| DroidRun StealthDriver | Custom stealth implementation | StealthDriver already provides Bezier swipes + word-by-word typing; only need to add typo simulation on top |

**Installation:**
```bash
uv add droidrun Pillow
```

Note: `droidrun` pulls in `async_adbutils`, `llama-index`, `httpx`, `pydantic`, and other dependencies automatically. The `openai` package is already in pyproject.toml from Phase 1.

## Architecture Patterns

### Recommended Project Structure
```
src/
  textingbot/
    agent/
      __init__.py
      orchestrator.py          # Persistent polling loop, app rotation, health monitoring
      device_agent.py          # DroidAgent wrapper (single-task lifecycle)
      stealth.py               # Extended stealth: typo simulation, timing variance
      allowlist.py             # App allowlist enforcement
      extraction/
        __init__.py
        base.py                # Base extraction interface
        messages.py            # Message extraction logic
        profiles.py            # Profile data extraction
        media.py               # Media download + vision description
      app_cards/
        __init__.py
        app_cards.json         # Package name -> markdown file mapping
        instagram.md           # Instagram DM/posts/stories navigation
        tinder.md              # Tinder messages/profiles navigation
        bumble.md              # Bumble messages/profiles navigation
        hinge.md               # Hinge messages/profiles navigation
        whatsapp.md            # WhatsApp messages navigation
        facebook_messenger.md  # Facebook Messenger navigation
        telegram.md            # Telegram messages navigation
    db/                        # (existing from Phase 1)
    memory/                    # (existing from Phase 1)
    models/
      extraction.py            # Pydantic models for structured extraction output
```

### Pattern 1: Persistent Polling Orchestrator
**What:** A long-running async loop that repeatedly creates short-lived DroidAgent tasks for each app, with health monitoring and reconnection
**When to use:** This is the core architecture for the 24/7 agent

```python
# Conceptual pattern -- not a copy-paste implementation
import asyncio
import random
from datetime import datetime
from droidrun import DroidAgent, DroidrunConfig
from droidrun.tools.driver.android import AndroidDriver
from droidrun.tools.driver.stealth import StealthDriver
from async_adbutils import adb

class DeviceOrchestrator:
    """Persistent orchestrator that wraps DroidRun's single-task DroidAgent
    in a continuous polling loop."""

    def __init__(self, config, db_conn, memory_root, allowed_apps):
        self.config = config
        self.db_conn = db_conn
        self.memory_root = memory_root
        self.allowed_apps = allowed_apps  # list of package names
        self.paused = False
        self.driver = None
        self.running = True

    async def run(self):
        """Main loop: connect -> poll apps -> sleep -> repeat."""
        while self.running:
            try:
                await self._ensure_connected()
                if not self.paused:
                    await self._poll_cycle()
                interval = self._calculate_interval()
                await asyncio.sleep(interval)
            except DeviceDisconnectedError:
                await self._reconnect_with_backoff()

    async def _poll_cycle(self):
        """One complete cycle: check all allowed apps in randomized order."""
        apps = list(self.allowed_apps)
        random.shuffle(apps)  # Randomized order per user decision
        for app_package in apps:
            if self.paused:
                break
            await self._check_app(app_package)

    async def _check_app(self, package_name: str):
        """Create a short-lived DroidAgent task to extract new data from one app."""
        goal = f"Open {package_name}, navigate to recent conversations, extract new messages"
        agent = DroidAgent(
            goal=goal,
            config=self.config,
            driver=self.driver,  # Reuse persistent driver
            custom_tools=self._build_extraction_tools(),
        )
        result = await agent.run()
        # Log result for activity tracking

    def _calculate_interval(self) -> float:
        """Variable polling: shorter during active hours (9am-11pm), longer at night."""
        hour = datetime.now().hour
        if 9 <= hour <= 23:
            return random.uniform(60, 180)   # 1-3 minutes during active hours
        return random.uniform(180, 300)       # 3-5 minutes at night
```

### Pattern 2: Driver Reuse Across Tasks
**What:** Create the AndroidDriver + StealthDriver once, pass it to each DroidAgent task via the `driver=` parameter
**When to use:** Always -- creating a new driver per task would reconnect ADB each time

```python
# Source: DroidAgent.__init__ signature accepts driver parameter
from droidrun.tools.driver.android import AndroidDriver
from droidrun.tools.driver.stealth import StealthDriver

# Create driver once at startup
driver = AndroidDriver(serial="DEVICE_SERIAL", use_tcp=True)
await driver.connect()
stealth_driver = StealthDriver(driver)

# Reuse for each task
agent = DroidAgent(
    goal="Extract messages from Instagram",
    config=config,
    driver=stealth_driver,  # Reused connection
    custom_tools=custom_tools,
)
result = await agent.run()
```

### Pattern 3: Custom Tools for DB/Filesystem Integration
**What:** Inject custom tools into DroidAgent that call the existing Phase 1 database insert functions and memory filesystem
**When to use:** Every extraction task -- the agent needs tools to store extracted data

```python
# Source: DroidRun custom tools documentation (docs/v5/features/custom-tools.mdx)
from textingbot.db.queries import insert_message, insert_post, insert_media_ref
from textingbot.memory.filesystem import create_person_dossier

def store_message(person_slug: str, app_name: str, content: str,
                  direction: str, timestamp: str, **kwargs) -> str:
    """Store an extracted message in the database."""
    try:
        insert_message(db_conn, person_slug, app_name, content,
                      direction, timestamp, "device_control")
        return f"Stored message for {person_slug}: {content[:50]}..."
    except Exception as e:
        return f"Error storing message: {e}"

custom_tools = {
    "store_message": {
        "parameters": {
            "person_slug": {"type": "string", "required": True},
            "app_name": {"type": "string", "required": True},
            "content": {"type": "string", "required": True},
            "direction": {"type": "string", "required": True},
            "timestamp": {"type": "string", "required": True},
        },
        "description": "Store an extracted message in the database with person slug association",
        "function": store_message,
    },
    # Similar tools: store_post, store_profile, store_media, etc.
}

agent = DroidAgent(
    goal="...",
    config=config,
    custom_tools=custom_tools,
)
```

### Pattern 4: Structured Output for Data Extraction
**What:** Use DroidRun's structured output feature with Pydantic models to extract typed data from app screens
**When to use:** Profile extraction, message list extraction, metadata extraction

```python
# Source: DroidRun structured output docs (docs/v5/features/structured-output.mdx)
from pydantic import BaseModel, Field
from typing import List, Optional

class ExtractedMessage(BaseModel):
    """A single message extracted from a conversation."""
    sender: str = Field(description="Name of the message sender")
    content: str = Field(description="Full text content of the message")
    timestamp: str = Field(description="Timestamp shown on the message, e.g. '2:30 PM' or 'Yesterday'")
    direction: str = Field(description="'incoming' if from the other person, 'outgoing' if from the user")
    has_media: bool = Field(description="Whether the message contains an image or video", default=False)

class ConversationMessages(BaseModel):
    """Messages extracted from a conversation screen."""
    messages: List[ExtractedMessage] = Field(description="List of messages visible on screen")
    person_name: str = Field(description="Name of the conversation partner")
    app_name: str = Field(description="App being viewed")
    has_more_messages: bool = Field(description="Whether scrolling up would reveal older messages", default=True)

agent = DroidAgent(
    goal="Read all visible messages in this conversation",
    config=config,
    output_model=ConversationMessages,
)
result = await agent.run()
if result.structured_output:
    messages = result.structured_output  # Typed ConversationMessages object
```

### Pattern 5: App Card Structure
**What:** Markdown files mapped to Android package names that teach the agent how to navigate each app
**When to use:** Every app -- the agent needs app-specific guidance

```json
// config/app_cards/app_cards.json
{
  "com.instagram.android": "instagram.md",
  "com.tinder": "tinder.md",
  "com.bumble.app": "bumble.md",
  "co.hinge.app": "hinge.md",
  "com.whatsapp": "whatsapp.md",
  "com.facebook.orca": "facebook_messenger.md",
  "org.telegram.messenger": "telegram.md"
}
```

```markdown
# Instagram DM App Card (example structure)

## Navigation
- Tap the messenger icon (top-right, paper plane icon) to open DMs
- Conversations are listed chronologically, newest at top
- Tap a conversation to open it
- Swipe down to refresh the conversation list

## Reading Messages
- Messages appear in chronological order (oldest at top)
- Scroll up to load older messages
- Blue messages are outgoing (from user), gray are incoming
- Tap and hold a message to see reactions
- Image messages show a thumbnail; tap to view full size

## Profile Access
- Tap the person's name/avatar at the top of a conversation
- Profile shows bio, posts, followers count
- Scroll down for posts grid

## Posts and Stories
- From the profile, scroll down to see the posts grid
- Tap a post to see caption, likes, comments
- Stories appear at the top of the feed as circular avatars

## Tips
- "Seen" indicator appears below messages that have been read
- Typing indicator shows "..." when the other person is typing
- Voice/video messages show duration; tap to play
- New messages that arrive during viewing will appear at the bottom
```

### Pattern 6: ADB Health Monitor and Reconnection
**What:** Background task that monitors ADB connection status and reconnects on drop
**When to use:** Runs alongside the main polling loop

```python
# Conceptual pattern using async_adbutils track_devices()
# Source: https://github.com/openatx/adbutils - track_devices() API

class ADBHealthMonitor:
    """Monitor ADB connection and trigger reconnection."""

    def __init__(self, device_serial: str, on_disconnect, on_reconnect):
        self.serial = device_serial
        self.on_disconnect = on_disconnect
        self.on_reconnect = on_reconnect
        self.connected = False

    async def monitor(self):
        """Watch for device state changes via ADB server."""
        while True:
            try:
                # Poll device list to check connection
                devices = await adb.list()
                serials = [d.serial for d in devices]
                if self.serial in serials and not self.connected:
                    self.connected = True
                    await self.on_reconnect()
                elif self.serial not in serials and self.connected:
                    self.connected = False
                    await self.on_disconnect()
                await asyncio.sleep(5)  # Check every 5 seconds (< 30s requirement)
            except Exception:
                await asyncio.sleep(5)

    async def reconnect_with_backoff(self):
        """Exponential backoff reconnection: 5s, 10s, 20s, 40s, cap at 60s."""
        delay = 5
        max_delay = 60
        while True:
            try:
                devices = await adb.list()
                if any(d.serial == self.serial for d in devices):
                    return True
                await asyncio.sleep(delay)
                delay = min(delay * 2, max_delay)
            except Exception:
                await asyncio.sleep(delay)
                delay = min(delay * 2, max_delay)
```

### Pattern 7: LLM Vision for Photo Descriptions
**What:** Use OpenAI Responses API with gpt-4.1-mini to generate text descriptions of extracted photos
**When to use:** After downloading a photo from a conversation or profile

```python
# Source: https://platform.openai.com/docs/guides/images-vision
import base64
from openai import OpenAI

async def describe_photo(image_bytes: bytes, context: str = "") -> str:
    """Generate a text description of a photo using LLM vision.

    Args:
        image_bytes: Raw PNG/JPEG image data
        context: Optional context (e.g., "dating profile photo", "Instagram post")

    Returns:
        Text description of the image for the texting agent's context
    """
    client = OpenAI()
    base64_image = base64.b64encode(image_bytes).decode("utf-8")

    prompt = (
        f"Describe this image in 2-3 sentences for context in a conversation. "
        f"Focus on: people, activities, locations, mood, and notable details. "
        f"Context: {context}" if context else
        "Describe this image in 2-3 sentences. Focus on people, activities, "
        "locations, mood, and notable details."
    )

    response = client.responses.create(
        model="gpt-4.1-mini",
        input=[{
            "role": "user",
            "content": [
                {"type": "input_text", "text": prompt},
                {
                    "type": "input_image",
                    "image_url": f"data:image/png;base64,{base64_image}",
                },
            ],
        }],
    )
    return response.output_text
```

### Anti-Patterns to Avoid
- **Creating a new AndroidDriver per task:** Driver creation involves ADB connection setup and Portal keyboard configuration. Create once, reuse via the `driver=` parameter on DroidAgent.
- **Using DroidRun's CLI for programmatic operation:** The CLI is for interactive use. Use the Python SDK (DroidAgent class) for programmatic integration.
- **Running DroidAgent.run() without timeout:** DroidAgent has a default 1000s timeout. For extraction tasks that should complete quickly, set a shorter timeout (e.g., 120-300s).
- **Storing extraction logic in App Cards:** App Cards are for UI navigation instructions only. Data extraction logic (what to extract, how to store it) belongs in custom tools and extraction modules.
- **Polling too frequently:** Sub-minute polling wastes LLM tokens and increases detection risk. The 1-5 minute range is a floor, not a target.
- **Ignoring DroidRun's event streaming:** Event streaming provides real-time visibility into agent actions. Feed events to the activity log (BACK-04 in future phase, but build the event capture now).

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Accessibility tree parsing | Custom ADB accessibility dumping | DroidRun Portal + AndroidStateProvider | Portal app handles accessibility service registration, tree serialization, element indexing; enormous complexity to replicate |
| Bezier curve swipes | Custom motion event injection | DroidRun StealthDriver | Already implements quadratic Bezier paths with Perlin noise jitter, ease-in/ease-out cubic interpolation |
| Word-by-word typing | Custom IME or character-by-character input | DroidRun StealthDriver.input_text() | Types word by word with 0.1-0.3s random delays between words; uses Portal keyboard for Unicode support |
| Randomized tap coordinates | Manual coordinate jitter | DroidRun StealthUIState | Taps within inner 40% safe zone of elements with random offsets |
| UI element resolution by index | Manual accessibility tree traversal | DroidRun UIState.get_element() | Recursive tree search with coordinate conversion, overlap detection, clear-point calculation |
| App card loading/caching | Custom file loading and injection | DroidRun LocalAppCardProvider | Handles JSON mapping, async file I/O, in-memory caching, automatic prompt injection |
| LLM agent orchestration | Custom prompt chaining for UI navigation | DroidRun DroidAgent (reasoning mode) | Manager/Executor loop with planning, error escalation, memory, and step limits |

**Key insight:** DroidRun handles the hardest problems (accessibility tree parsing, LLM-driven navigation, stealth interactions). The custom work is in wrapping it for persistent operation, writing App Cards, and integrating with the TextingBot database/filesystem.

## Common Pitfalls

### Pitfall 1: DroidRun Designed for Single-Task, Not Persistent Operation
**What goes wrong:** Running DroidAgent in a loop without proper lifecycle management causes memory leaks, stale state, and zombie LLM connections
**Why it happens:** DroidAgent creates new LlamaIndex workflows, LLM connections, and agent instances each run. These accumulate if not cleaned up.
**How to avoid:** Create a new DroidAgent for each task but reuse the AndroidDriver. Keep task goals narrow and short-lived (extract from one app, not all apps at once). Monitor memory usage.
**Warning signs:** Increasing memory usage over time; `asyncio.TimeoutError` on agent runs; LLM API rate limiting

### Pitfall 2: App Cards Require Real-Device Testing
**What goes wrong:** App Cards written from documentation or screenshots don't match actual UI behavior on real devices
**Why it happens:** Android apps render differently across device sizes, OS versions, and app versions. UI elements change between app updates. Element names in the accessibility tree don't always match visible text.
**How to avoid:** Always test App Cards against a real device running the actual app. Use DroidRun's debug mode (`config.logging.debug = True`) to see the accessibility tree. Iterate on cards by running extraction tasks and observing failures.
**Warning signs:** Agent fails to find expected UI elements; navigation steps that work in one app version break in another

### Pitfall 3: Portal App Accessibility Service Gets Disabled
**What goes wrong:** Android can disable accessibility services after security updates, battery optimization, or app crashes. Without the accessibility service, DroidRun cannot read the UI tree.
**Why it happens:** Android aggressively manages accessibility services for battery and security. The Portal app must be whitelisted from battery optimization.
**How to avoid:** On setup, disable battery optimization for Portal app. Include accessibility service check in the health monitor. Re-enable programmatically via ADB if needed: `adb shell settings put secure enabled_accessibility_services com.droidrun.portal/com.droidrun.portal.DroidrunAccessibilityService`
**Warning signs:** `get_state()` returns empty or error; `get_ui_tree()` fails consistently

### Pitfall 4: Full Message History Extraction is Expensive
**What goes wrong:** Scrolling back through an entire conversation history on first encounter consumes many LLM tokens (one agent step per scroll), takes a long time, and risks triggering app anti-automation
**Why it happens:** The user requires full message history extraction on first encounter. Long conversations (hundreds or thousands of messages) require extensive scrolling.
**How to avoid:** Set a reasonable step limit per history extraction (e.g., max 50 scroll-backs). Use the ScripterAgent for batch data processing rather than extracting every message individually. Consider a "depth limit" that can be configured per app.
**Warning signs:** Single extraction task exceeds 15+ minutes; LLM costs spike; app shows anti-automation warnings

### Pitfall 5: ADB Connection Silently Degrades
**What goes wrong:** ADB connection remains "established" but becomes unresponsive (commands hang or timeout). The device appears connected but operations fail.
**Why it happens:** USB cable issues, phone entering deep sleep, ADB server state corruption. `adb devices` still shows the device, but commands timeout.
**How to avoid:** Implement active health checks (e.g., `driver.get_date()` as a heartbeat) in addition to connection monitoring. If a health check fails, kill and restart the ADB server before reconnecting.
**Warning signs:** Commands hanging; `asyncio.TimeoutError` on basic operations; increasing retry counts

### Pitfall 6: Stealth Timing Adds Up Across 7 Apps
**What goes wrong:** With human-like delays on every interaction across 7 apps, a single polling cycle takes 30+ minutes, making the 1-5 minute polling interval impossible
**Why it happens:** Stealth requires delays between taps (0.5-2s), scrolls (1-3s), word-by-word typing (0.1-0.3s per word), and app transitions (2-5s)
**How to avoid:** Design extraction tasks to be minimal per cycle -- only check for NEW messages/content since last check, not re-read everything. Prioritize apps by recent activity. Skip apps with no changes detected.
**Warning signs:** Full polling cycles exceeding 10 minutes; always running behind on message extraction

### Pitfall 7: Screenshot-Based Media Extraction is Lossy
**What goes wrong:** Taking screenshots to "extract" photos from conversations gives you low-resolution, UI-overlaid versions of the original images
**Why it happens:** Android accessibility tree doesn't provide direct image URLs. The only way to capture images through the UI is via screenshots.
**How to avoid:** Accept this limitation. Use the DroidRun screenshot API to capture the best available quality. Crop the image to remove UI chrome before saving. The LLM vision description is the primary value -- the texting agent references descriptions, not raw images. For profile photos on dating apps, navigate to full-screen photo view before capturing.
**Warning signs:** Blurry or truncated images; UI elements (status bar, navigation) visible in saved photos

## Code Examples

### DroidRun Configuration for TextingBot

```python
# Source: DroidRun docs (docs/v5/sdk/configuration.mdx, docs/v5/sdk/droid-agent.mdx)
from droidrun.config_manager import DroidrunConfig, AgentConfig, DeviceConfig, ToolsConfig, LoggingConfig

def create_droidrun_config(device_serial: str | None = None) -> DroidrunConfig:
    """Create DroidRun config optimized for TextingBot extraction tasks."""
    return DroidrunConfig(
        agent=AgentConfig(
            reasoning=True,           # Use Manager/Executor for reliable navigation
            max_steps=30,             # Limit steps per task
        ),
        device=DeviceConfig(
            serial=device_serial,     # None = auto-detect
            use_tcp=True,             # TCP is faster than content provider
        ),
        tools=ToolsConfig(
            stealth=True,             # Enable StealthDriver + StealthUIState
        ),
        logging=LoggingConfig(
            debug=False,              # Enable during development
            save_trajectory="none",   # Don't save trajectories in production
        ),
        llm_profiles={
            "manager": {
                "provider": "OpenAI",
                "model": "gpt-4o",
                "temperature": 0.2,
            },
            "executor": {
                "provider": "OpenAI",
                "model": "gpt-4o-mini",
                "temperature": 0.1,
            },
            "fast_agent": {
                "provider": "OpenAI",
                "model": "gpt-4o-mini",
                "temperature": 0.2,
            },
            "structured_output": {
                "provider": "OpenAI",
                "model": "gpt-4o-mini",
                "temperature": 0.0,
            },
        },
    )
```

### App Allowlist Enforcement

```python
# Allowlist check wrapping the orchestrator's app-check cycle
ALLOWED_APPS = {
    "com.instagram.android",
    "com.tinder",
    "com.bumble.app",
    "co.hinge.app",
    "com.whatsapp",
    "com.facebook.orca",
    "org.telegram.messenger",
}

async def check_app_allowed(driver, package_name: str) -> bool:
    """Verify the target app is in the allowlist before interacting."""
    if package_name not in ALLOWED_APPS:
        return False
    return True

async def verify_foreground_app(driver, expected_package: str) -> bool:
    """After opening an app, verify it's actually in the foreground.
    If a different app is in foreground, abort."""
    state = await driver.get_ui_tree()
    phone_state = state.get("phone_state", {})
    current_package = phone_state.get("currentPackage", "")
    if current_package != expected_package:
        if current_package not in ALLOWED_APPS:
            # Non-allowed app detected, press home and abort
            await driver.press_key(3)  # HOME key
            return False
    return True
```

### Activity Log Entry Schema

```sql
-- Additional schema for Phase 2 activity logging
CREATE TABLE IF NOT EXISTS activity_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_type TEXT NOT NULL DEFAULT 'device_control',
    event_type TEXT NOT NULL,       -- 'app_check', 'message_extracted', 'profile_extracted',
                                     -- 'media_saved', 'error', 'connection_lost', 'reconnected',
                                     -- 'app_flagged', 'cycle_complete'
    app_name TEXT,                  -- which app, if applicable
    person_slug TEXT,               -- which person, if applicable
    detail TEXT,                    -- JSON with event-specific details
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE INDEX IF NOT EXISTS idx_activity_log_created
    ON activity_log(created_at);
CREATE INDEX IF NOT EXISTS idx_activity_log_type
    ON activity_log(event_type);
```

### Media Extraction with Vision Description

```python
import base64
import os
from datetime import datetime
from openai import OpenAI
from textingbot.db.queries import insert_media_ref
from textingbot.memory.filesystem import get_person_media_dir

async def extract_and_describe_media(
    driver, db_conn, person_slug: str, memory_root: str,
    context: str = "conversation photo"
) -> str:
    """Capture current screen photo, describe it with LLM vision, save to disk.

    Returns the filename of the saved media file.
    """
    # 1. Screenshot the current view (photo should be in full-screen view)
    screenshot_bytes = await driver.screenshot()

    # 2. Generate description using LLM vision
    client = OpenAI()
    base64_image = base64.b64encode(screenshot_bytes).decode("utf-8")
    response = client.responses.create(
        model="gpt-4.1-mini",
        input=[{
            "role": "user",
            "content": [
                {"type": "input_text", "text": (
                    f"Describe this {context} in 2-3 sentences. "
                    "Focus on people, activities, locations, mood, and notable details. "
                    "If the image has no useful visual content, say 'No useful content'."
                )},
                {"type": "input_image", "image_url": f"data:image/png;base64,{base64_image}"},
            ],
        }],
    )
    description = response.output_text

    # 3. Save to per-person media directory
    now = datetime.now()
    short_desc = description[:40].lower().replace(" ", "-").replace(".", "")
    filename = f"{now.strftime('%Y%m%d')}-{now.strftime('%H%M%S')}-{short_desc}.png"

    media_dir = os.path.join(memory_root, person_slug, "medias")
    os.makedirs(media_dir, exist_ok=True)
    filepath = os.path.join(media_dir, filename)

    with open(filepath, "wb") as f:
        f.write(screenshot_bytes)

    # 4. Store media reference in database
    insert_media_ref(db_conn, person_slug, filename, "message")

    return filename
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| DroidRun v3 (AdbTools monolith) | DroidRun v5 (Driver/Provider/Agent architecture) | v4-v5, 2025 | Clean separation of device I/O, state parsing, and agent logic; injectable drivers; App Cards system |
| adbutils (sync) | async_adbutils | 2024-2025 | Async ADB operations; non-blocking device communication; required by DroidRun |
| Custom accessibility parsing | Portal app + content provider/TCP | DroidRun Portal | Reliable accessibility tree access without root; automatic IME keyboard for text input |
| Screenshot-only UI understanding | Accessibility tree + optional screenshots | DroidRun v4+ | Structured text representation of UI is faster and cheaper than vision-only approaches |
| Chat Completions API for vision | Responses API with input_image | OpenAI 2025 | Unified API for text + vision; better structured output support |

**Deprecated/outdated:**
- **DroidRun v3 `AdbTools` class:** Replaced by Driver/Provider architecture in v4-v5. Do not reference old AdbTools patterns.
- **DroidRun `tools=` parameter (DeviceDriver):** Renamed to `driver=` in DroidAgent constructor.
- **adbutils (synchronous version):** DroidRun uses async_adbutils internally. Do not mix sync adbutils with async DroidRun code.

## Open Questions

1. **DroidRun LLM cost per extraction cycle**
   - What we know: Each DroidAgent task uses LLM calls for Manager planning, Executor actions, and structured output extraction. With reasoning mode, a typical task might use 5-15 LLM calls.
   - What's unclear: The exact token cost per polling cycle across 7 apps. With the ChatGPT subscription model, it's unclear if there are per-minute rate limits that would constrain polling frequency.
   - Recommendation: Start with a generous 5-minute polling interval and measure actual LLM usage. Optimize by caching unchanged state and skipping apps with no new activity. Log token usage per cycle for cost monitoring.

2. **App Card accuracy without real-device testing**
   - What we know: App Cards must be tested against real app instances on a physical device. We can author initial drafts from app UI knowledge, but accuracy depends on the specific Android version, app version, and device screen size.
   - What's unclear: How often apps update their UI in ways that break App Cards. Whether there are undocumented accessibility tree patterns that require discovery.
   - Recommendation: Author draft App Cards for all 7 apps, but plan for iterative refinement during real-device testing. Consider a "Card Confidence" field to track which cards are verified vs. draft. Instagram first as reference implementation.

3. **Typo simulation in StealthDriver**
   - What we know: StealthDriver provides word-by-word typing with random delays. The user decision requires "occasional typos and corrections when typing messages." StealthDriver does NOT currently implement typo simulation.
   - What's unclear: Best approach for typo simulation -- insert wrong characters then backspace? Swap adjacent characters? How frequent should typos be?
   - Recommendation: Build a thin wrapper around StealthDriver.input_text() that occasionally (5-10% of words) inserts a nearby-key typo character, waits 0.3-1.0s, then sends backspace + correct character. Implement in `agent/stealth.py` as `TypoStealthDriver`.

4. **Full message history scrollback on first encounter**
   - What we know: User requires full history extraction on first scan. This means scrolling up through the entire conversation until reaching the top or a configurable limit.
   - What's unclear: How many messages constitute a "typical" full history. Whether scrollback will trigger rate limiting or anti-automation in any of the 7 apps.
   - Recommendation: Implement with a configurable depth limit (default: 100 messages or 50 scroll-backs, whichever comes first). Log the extraction depth so the user can see if conversations were truncated. Monitor for anti-automation responses during scrollback.

5. **Android package names for target apps**
   - What we know: Package names needed for App Cards mapping and allowlist
   - What's verified: com.instagram.android, com.tinder, com.bumble.app, co.hinge.app, com.whatsapp, com.facebook.orca, org.telegram.messenger
   - What's unclear: These are standard package names but should be verified on the actual device using `adb shell pm list packages | grep <name>`
   - Recommendation: Verify all package names during initial device setup. Store in config rather than hardcoding.

6. **Schema additions for Phase 2**
   - What we know: Phase 1 schema covers messages, posts, media_refs, persons, and agent_state. Phase 2 needs an activity_log table for detailed agent logging, and likely an app_allowlist table.
   - What's unclear: Whether existing schema needs modifications (e.g., additional columns on messages table for metadata like read receipts, typing indicators).
   - Recommendation: Add activity_log and app_allowlist tables via schema migration. Add optional metadata columns to messages table (metadata TEXT for JSON of read_receipt, reaction, etc.) rather than adding many nullable columns.

## Sources

### Primary (HIGH confidence)
- DroidRun source code (`references/droidrun/`) - v0.5.0.dev6 - Full agent architecture, App Cards, StealthDriver, custom tools, event streaming, structured output
- [DroidRun v5 Documentation](https://docs.droidrun.ai) - Architecture, App Cards, SDK reference, device setup
- [OpenAI Vision/Images Guide](https://platform.openai.com/docs/guides/images-vision) - Responses API with input_image, base64 encoding, gpt-4.1-mini vision support
- [OpenAI Platform Documentation](https://platform.openai.com) via Context7 - Responses API image input methods, supported formats
- Phase 1 Research and Implementation (`01-RESEARCH.md`, `src/textingbot/`) - Existing schema, query patterns, filesystem operations

### Secondary (MEDIUM confidence)
- [openatx/adbutils](https://github.com/openatx/adbutils) - track_devices() API for connection monitoring, wait_for() for state changes
- [adbutils-async on PyPI](https://pypi.org/project/adbutils-async/) - Async variant used by DroidRun
- [DroidRun GitHub](https://github.com/droidrun/droidrun) - Repository, latest version info, community usage

### Tertiary (LOW confidence)
- **Exact LLM token costs per extraction cycle** - Unmeasured; depends on conversation length, app complexity, and LLM model pricing. Needs empirical measurement.
- **Anti-automation detection thresholds per app** - Varies by app and changes over time. No reliable public documentation exists for Tinder/Bumble/Hinge detection systems.
- **Android package names** - Standard names verified from DroidRun docs and common knowledge, but should be confirmed on the actual device.

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH - DroidRun source code directly available in references/; API patterns verified from official docs
- Architecture: HIGH - Persistent polling loop is well-understood pattern; DroidRun's DroidAgent accepts driver injection for reuse
- App Cards: MEDIUM - Structure is well-documented, but actual content requires real-device testing and iterative refinement
- Stealth: HIGH - StealthDriver and StealthUIState source code reviewed; only typo simulation needs custom implementation
- ADB monitoring: MEDIUM - async_adbutils track_devices() documented but not tested in persistent operation context
- Pitfalls: HIGH - Based on DroidRun architecture analysis and known ADB/accessibility limitations

**Research date:** 2026-02-22
**Valid until:** 2026-03-08 (14 days -- DroidRun is actively developed; App Card patterns may need updates with app version changes)
