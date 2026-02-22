# Phase 2: Device Control Agent - Context

**Gathered:** 2026-02-22
**Status:** Ready for planning

<domain>
## Phase Boundary

The device control agent connects to an Android phone via ADB, reads messages from allowed apps, extracts data (messages, profiles, posts, media), and stores it in the database. The agent runs 24/7 with health monitoring and automatic reconnection. Sending messages is Phase 4. The texting agent (Phase 3) consumes the data this agent produces.

</domain>

<decisions>
## Implementation Decisions

### Target Apps and Priority
- 7 apps total: Instagram, Tinder, Bumble, Hinge, WhatsApp, Facebook Messenger, Telegram
- iMessage/SMS dropped from scope
- Telegram added to the original list
- Reference implementation: Instagram DMs first
- Rollout order: Instagram → Tinder → Bumble → Hinge → WhatsApp → Facebook Messenger → Telegram
- Tinder is the primary dating app
- All 7 App Cards must be authored AND tested/verified in this phase — no untested cards shipped
- 1-on-1 conversations only — no group chat support
- Phone is dedicated to the bot when running (not a shared-use device)

### Data Extraction — Dating Apps (Tinder, Bumble, Hinge)
- Extract messages AND full profiles (bio, prompts, photos, interests, distance)
- Re-check profiles periodically (not just on first match) to catch updates
- Full message history extraction on first encounter (scroll back and capture everything)
- Capture all available metadata: read receipts, typing indicators, reactions/likes, timestamps

### Data Extraction — Messaging Apps (WhatsApp, Telegram, Facebook Messenger)
- Extract messages + profile picture + status/about text
- Full message history extraction on first encounter
- Capture all available metadata: read receipts, typing indicators, reactions, timestamps

### Data Extraction — Instagram
- Extract DMs + posts + stories from people you're DMing
- Posts: captions + comments + visual content
- Stories: visual content + any text overlays
- Full DM history extraction on first encounter

### Media Extraction
- Download photos AND generate text descriptions (LLM vision)
- Photos stored in per-person media directories
- Descriptions stored for LLM context (texting agent can reference without seeing the image)

### Stealth and Detection
- Moderate concern — reasonable stealth without major speed sacrifice
- Always human-like interaction timing (no fast mode, even for bulk operations)
- Bezier curve swipes, word-by-word typing with random delays, randomized tap coordinates
- Simulate occasional typos and corrections when typing messages
- Randomized app check order each cycle (not fixed rotation)
- Variable polling frequency — more frequent during active hours, less at night
- Agent runs anytime (no restricted hours)
- Just wait between cycles — no idle behavior simulation
- If an app flags the agent (CAPTCHA, verification, restriction): stop that app, continue others, alert user

### Agent Runtime Behavior
- Runs 24/7 as a persistent background agent
- Manual pause switch — when paused, bot does not interact with the phone at all
- Polling interval: 1-5 minutes between full app check cycles
- Apps/conversations with recent activity get checked first (priority by recency)
- Sequential app processing — one app at a time (inherent ADB limitation)
- ADB reconnection: retry indefinitely on connection drop
- App crash recovery: automatically reopen crashed apps, but do not reboot the phone
- Detailed activity log visible in the web UI (which apps checked, messages found, actions taken)
- Notifications: web UI + push notifications for critical events (errors, flags, connection issues)

### Claude's Discretion
- Exact polling interval within 1-5 minute range
- Profile re-check frequency (daily, every few days, etc.)
- How to handle photos with no useful visual content
- Activity log retention policy
- Exact reconnection backoff strategy
- Push notification delivery mechanism (until Phase 5 frontend exists)

</decisions>

<specifics>
## Specific Ideas

- Agent should feel autonomous and reliable — "set it and forget it" until something goes wrong
- The phone is a dedicated bot phone, not shared with personal use
- Typing simulation includes occasional typos + corrections for realism
- Full history on first scan is important — existing conversations need full context for the texting agent

</specifics>

<deferred>
## Deferred Ideas

- iMessage/SMS support — revisit if needed, requires Mac relay or different approach
- Group chat monitoring — could be its own phase if needed later
- User-configurable priority per conversation/app — could enhance the priority system later
- Scheduled operating windows — currently runs 24/7, but scheduled mode could be added

</deferred>

---

*Phase: 02-device-control-agent*
*Context gathered: 2026-02-22*
