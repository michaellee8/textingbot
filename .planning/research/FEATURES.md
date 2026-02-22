# Feature Research

**Domain:** Autonomous AI-powered texting bot with Android device control for dating and messaging apps
**Researched:** 2026-02-22
**Confidence:** MEDIUM (competitor features well-documented; novel combination of full device control + memory system has few direct precedents)

## Feature Landscape

### Table Stakes (Users Expect These)

Features users assume exist. Missing these = product feels incomplete.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| Message reading and extraction | Core function. Every competitor (YourMove, Winggg, CupidBot) starts by reading conversations. Without reading messages there is nothing to respond to. | HIGH | Requires reliable ADB + accessibility tree parsing via droidrun. Must handle diverse app UI layouts across Tinder, Bumble, Hinge, WhatsApp, Instagram, Facebook, iMessage/SMS. DroidRun App Cards system helps per-app navigation but each app needs its own card authored. |
| AI-generated response drafts (2-3 options) | Standard in YourMove AI (3 openers in 5 seconds), Winggg (contextual replies), FireTexts (multiple tone options). Users expect choices, not a single take-it-or-leave-it response. | MEDIUM | GPT-5.3-codex via ChatGPT subscription. Each draft should offer a different tone/angle (e.g., playful, sincere, witty) so the user picks what feels right. Prompt caching critical here for latency. |
| Human-in-the-loop approval workflow | Fundamental trust mechanism. Users will not hand over their dating life to an unsupervised bot on day one. N8n, Zapier, LangChain all standardize the approve/edit/reject pattern for AI agent actions. | MEDIUM | Three actions per draft: approve as-is, edit then send, dismiss. Chat list view shows pending drafts with badge counts. Must feel snappy -- tap, review, send. |
| Conversation context awareness | Every credible competitor does this. Winggg analyzes "ongoing conversations," YourMove reads conversation history. Without context, responses are generic and immediately spotted as AI. | HIGH | Requires the full memory pipeline: recent messages in context window + vector/full-text search for older messages + per-person markdown dossiers. Heaviest table-stakes feature by implementation cost. |
| App allowlist (programmatic safety boundary) | Users need to trust the bot will not accidentally interact with their banking app, work Slack, or other sensitive apps. This is a hard safety requirement, not a nice-to-have. | LOW | Simple allowlist of package names (e.g., `com.tinder`, `com.whatsapp`). Device control agent checks current foreground app against allowlist before any interaction. Block by default, allow explicitly. |
| Multi-app support (dating + messaging) | CupidBot supports Tinder + Grindr. Winggg works on "any dating or messaging app." Users talk to matches across Tinder, then move to WhatsApp or Instagram. A single-app bot is useless for real dating workflows. | HIGH | DroidRun is app-agnostic via accessibility tree, but each app needs an App Card for reliable navigation. Initial set: Tinder, Bumble, Hinge, WhatsApp, Instagram DMs. More can be added via community App Cards later. |
| Chat list UI with pending drafts | The primary UX pattern for messaging products. Users see all conversations at a glance, which ones need attention (pending drafts), and tap to review. Every messaging app uses this pattern -- users understand it intuitively. | MEDIUM | PWA with Vite + shadcn/ui + Zustand. Each conversation row shows: person name/avatar, last message preview, draft count badge, last activity timestamp. Tap to expand draft review view. |
| Person identity tracking | Users expect the bot to know who they are talking to. Mixing up details between people is an instant trust-breaker. | MEDIUM | Person slug system with fixed identifiers. Database maps usernames/display names to slugs. Slug never changes even if the person changes their username on a platform. |
| Desktop app packaging for non-technical users | Target audience is "too busy to text," not developers. If setup requires terminal commands, they will not use it. CupidBot and other SaaS competitors have zero-setup web apps; a local tool must compensate with guided setup. | HIGH | Electron or Tauri wrapping the Python backend + PWA frontend. Bundled ADB binaries. System tray operation. Guided wizard for USB debugging setup with step-by-step instructions. |
| Authentication (JWT with temp token exchange) | Security baseline. The bot controls dating apps with private conversations. Random localhost access or network exposure without auth is unacceptable. | LOW | System tray generates single-use temp token URL with 5-minute expiry. Browser exchanges for refresh + auth JWT stored in IndexedDB. Standard pattern, low complexity. |

### Differentiators (Competitive Advantage)

Features that set the product apart. Not required, but valuable.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| Full autonomous device control (not screenshot-based) | Unlike YourMove/Winggg/FireTexts which require manual screenshot uploads, this bot reads and sends autonomously via ADB + accessibility tree. No copy-paste workflow. True hands-free operation. This is THE core differentiator -- no competitor does this with a desktop-first local-only approach. | HIGH | DroidRun provides the foundation. StealthDriver (Bezier curves for swipes, word-by-word typing with random delays, randomized tap coordinates within element bounds) makes interactions look human. This separates a real bot from a "paste my suggestion" tool. |
| YOLO mode (fully autonomous responses) | CupidBot offers full automation but as a cloud SaaS with no user control or transparency. TextingBot's YOLO mode gives users the same automation but locally, with safety gates, and the ability to switch back to approval mode instantly. | HIGH | Two-layer safety: (1) confidence scoring on each draft -- only auto-send if confidence exceeds user-configurable threshold, (2) separate LLM safety filter call to catch problematic content (harassment, overly sexual for context, identity reveals). Must be opt-in per conversation, never default on. |
| Per-person markdown dossier memory system | No competitor maintains structured, human-editable, git-backed memory files per person. ChatGPT/Claude have general memory but not per-contact dossiers with important_facts, personality, preferences, communication_style, important_dates. This makes conversations feel deeply personal even after weeks of silence. | HIGH | Seven markdown files per person: important_facts, short_term_facts, important_dates, personality, preferences, communication_style, specific_communication_style. Git-tracked for rollback. Agent reads these into context window; user can edit via UI. The "never forgets a birthday" advantage. |
| Hybrid memory (vector DB + markdown files) | Combines the queryability of vector/full-text search (find "that restaurant she mentioned 3 weeks ago") with the readability/editability of markdown files (see exactly what the bot "knows"). No competitor has this dual approach. Memoria research paper (arXiv 2512.12686) validates dual-memory architectures academically -- 38.7% reduction in inference time vs. full-context prompting. | HIGH | libSQL with vector search (F32_BLOB) for messages/posts/embeddings. Markdown files for curated per-person knowledge. Vector search retrieves relevant historical messages; markdown provides stable personality/fact context. Both feed into the texting agent's prompt prefix (cacheable). |
| Communication style matching ("sounds like you") | Winggg claims to match "your natural tone" but relies on generic fine-tuning. RIZZ AI offers "conversation tone analysis" but no user control over it. TextingBot maintains a `me/communication_style.md` dossier that the user can explicitly tune, plus per-person `specific_communication_style.md` for adapting tone to different people (formal with some, casual with others). | MEDIUM | The `me/` memory directory captures the user's own communication patterns. The texting agent reads both `me/communication_style.md` AND `{person}/specific_communication_style.md` to adapt output. User can edit these to correct when the bot gets their voice wrong. Explicit control beats implicit learning. |
| Git-backed memory rollback | No competitor offers version control on what the AI "knows." When the bot makes a bad inference (misidentifies a preference, records wrong facts), the user can roll back via git history. This is a trust-building feature that addresses the core fear: "what if the AI says something wrong because it remembered wrong?" | LOW | Markdown memory directory is a git repo. Agent has limited git tools (stage + commit only, no destructive operations). User can view commit history in UI and revert specific changes. Low complexity because git does the heavy lifting. |
| Local-first privacy (no cloud, no data sharing) | CupidBot, YourMove, and other SaaS competitors send conversations to their servers. TextingBot runs entirely on localhost. Messages, memories, and photos never leave the user's machine. With 60% of daters detecting AI messages (Norton 2025 survey), users increasingly want tools that do not expose their private conversations. | LOW | Architecture decision, not a feature to build. Backend runs on localhost, PWA connects to localhost. No cloud sync, no telemetry, no remote access by default. This is a positioning differentiator that costs nothing to implement. |
| Media extraction and storage per person | No competitor extracts and stores photos from conversations and dating profiles. TextingBot's device control agent captures photos, building a visual record per person. Useful for the user to review who they are talking to without re-opening the app. | MEDIUM | Append-only media storage in `{person_slug}/medias/`. Agent can add but never delete (safety constraint). Git-ignored (binary files too large). Named with `{date}-{time}-{short-description}` slug. Database messages and memory files reference media by filename. |
| Prompt caching architecture | With ChatGPT subscription (not per-token API billing), cost is less of a concern, but latency is. Stable prompt prefixes enable OpenAI prompt caching for faster responses. This is an architectural differentiator that makes the bot feel snappier. | MEDIUM | Design all prompts with stable prefix (system prompt + memory files + person dossier) and variable suffix (recent messages + new input). OpenAI caches the prefix across calls to the same thread. After context compaction via /response/compact, re-read memory files to rebuild the cacheable prefix. |
| User-editable memory via UI | While competitors learn silently (and sometimes wrongly), TextingBot lets users directly edit what the bot knows about each person. See the personality dossier, correct wrong facts, add context the bot missed. Full transparency into the "AI's brain." | MEDIUM | PWA UI shows all markdown memory files per person as editable text. Inline editing with save. Changes saved to filesystem and auto-committed to git. Agent re-reads files on next interaction. If it is not in the files or DB, the bot does not know it. |
| Context compaction with memory re-read | Conversations survive beyond LLM context limits without losing accumulated knowledge. Long-running conversations (weeks/months of daily texting) would otherwise hit context walls. | MEDIUM | OpenAI /response/compact compresses the thread. After compaction, the texting agent re-reads all markdown memory files for the person to rebuild stable context. The dossier system acts as "compressed knowledge" that survives compaction. |
| Post/profile extraction from dating apps | Bot learns about the person from their public profile and posts, not just direct messages. Richer context produces more relevant responses. | HIGH | Device control agent navigates to profiles, reads accessibility tree, extracts structured data (bio, interests, photos, posts). Requires per-app logic since profile layouts differ significantly across Tinder, Bumble, Hinge, Instagram. |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem good but create problems.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| Group chat support | Users are in group chats on WhatsApp, Instagram, etc. and want the bot to handle those too. | Dramatically increases complexity: who to respond to, when to stay silent, managing multiple personality contexts simultaneously, risk of embarrassing public mistakes visible to many people. CupidBot and all competitors explicitly avoid group chats. Multi-person dynamics are fundamentally different from 1:1 courtship. | Defer entirely to v2+. Focus on 1:1 conversations where the bot's value is clearest and risk of embarrassment is lowest. |
| Automatic swiping/matching | CupidBot offers automated swiping. Users want a fully hands-off experience from match to date. | Swiping involves subjective visual preference that is hard to learn reliably, risks wasting limited daily swipes on bad matches, and is the most detectable bot behavior by dating apps (timing patterns, swipe rate, swipe-to-match ratios). Getting banned destroys the user's match history and ELO score. | Keep swiping manual. Focus the bot on the harder, higher-value problem: maintaining engaging conversations once matched. Users can use separate tools like Auto Swipe (Chrome extension) if they want swiping automation. |
| Multi-LLM provider support | Users might prefer Claude, Gemini, or local models for cost, privacy, or preference reasons. | GPT-5.3-codex via ChatGPT subscription is the only model that supports third-party app access through a subscription model (avoiding direct API billing). Supporting multiple providers adds prompt engineering complexity (different system prompt formats, different context limits, different caching strategies, different response qualities, different tool calling formats). | Lock to GPT-5.3-codex only. Revisit only if another provider offers comparable subscription-based third-party access. |
| Voice/video message handling | Some dating conversations move to voice messages (especially WhatsApp, Instagram). Missing these means missing context. | Adds speech-to-text, text-to-speech, voice cloning, and video processing requirements. Massive scope expansion with each needing its own pipeline. Voice cloning for dating has severe ethical implications and legal risks in multiple jurisdictions. | Text-only. If a voice message arrives, the bot flags it for user attention ("Voice message from [person] -- please listen and respond manually") and pauses drafting until the user provides context about what was said. |
| Cloud sync / remote access | Users might want to check their bot from work, phone, or while traveling. | Exposes private dating conversations and personal data over the network. Security surface area explodes (need proper TLS, authentication hardening, DDoS protection). Data sovereignty is compromised. A single security breach leaks extremely sensitive personal data. | Localhost only by default. Advanced setting for local network access (same WiFi). Never cloud. Users who need remote access can set up their own VPN/tunnel. |
| Real-time push notifications to phone | Users want to know immediately when a draft is ready for approval, even when away from their computer. | Requires a separate notification infrastructure (push service registration, companion mobile app or SMS gateway). Adds mobile development scope. The phone is the device being controlled by the bot -- sending notifications to it creates a confusing UX loop. | Desktop system tray notifications when drafts are ready. Browser notifications from the PWA when the tab is open. No mobile push in v1. |
| Automated date scheduling with calendar integration | CupidBot integrates with Google/Apple calendar to auto-schedule dates. | Requires OAuth flows for Google Calendar / Apple Calendar APIs, timezone handling, availability parsing from natural language, conflict detection. The bot suggesting "want to grab coffee Saturday?" is fine; the bot creating calendar events and managing logistics is over-scoped and risky (double-booking, wrong venue, wrong time). | The texting agent can draft messages that propose dates and times. Actual calendar integration is out of scope. Users manage their own calendar. |
| Profile optimization / photo enhancement | YourMove, ROAST, TinderProfile.ai, and others offer AI profile review, bio writing, and photo enhancement. | Completely different problem domain from conversation management. Requires image analysis ML models, bio copywriting pipelines, A/B testing frameworks. Dilutes product focus and competes with well-established specialized tools. | Stay focused on conversations. Users can use any existing profile optimization tool (ROAST, YourMove profile writer) alongside TextingBot. |
| Sentiment analysis dashboard / conversation analytics | Track conversation sentiment over time, success rates, response rates, time-to-date metrics. | Adds analytics infrastructure (data aggregation, charting, time-series storage). Users want dates, not dashboards. The people who want dashboards are building products, not using dating apps. | The texting agent uses sentiment awareness internally to adapt response tone. No external analytics surface. If conversations go well, the user gets dates -- that is the only metric that matters. |
| Custom LLM fine-tuning / model training | Users might want to fine-tune a model on their actual message history for better style matching. | Requires ML infrastructure, training data pipelines, GPU access, model hosting. Way out of scope for a desktop app. ChatGPT subscription access does not support fine-tuned models. | Prompt engineering with communication_style.md files provides explicit, user-controllable style matching. In-context learning via few-shot examples in the style file, not fine-tuning. |
| Go/Rust backend rewrite | Python is slow, packaging Python apps is painful, users might prefer a single binary. | DroidRun is deeply Python (async, LlamaIndex, adbutils). Rewriting means re-implementing all device control logic, losing access to droidrun updates, and spending months on infrastructure instead of features. Performance bottleneck is LLM API latency, not backend language speed. | Keep Python. Use PyInstaller or cx_Freeze for packaging. Invest packaging effort in Tauri/Electron wrapper instead. |

## Feature Dependencies

```
[ADB Device Connection]
    |-- requires --> [Bundled ADB Binaries]
    |-- requires --> [USB Debugging Enabled on Phone]
    |-- enables --> [App Allowlist Check]
    |                   |-- gates --> [Device Control Agent]

[Device Control Agent (droidrun)]
    |-- requires --> [ADB Device Connection]
    |-- requires --> [App Allowlist Check]
    |-- requires --> [App Cards (per-app navigation guides)]
    |-- uses -----> [StealthDriver (human-like interaction)]
    |-- enables --> [Message Reading/Extraction]
    |                   |-- feeds --> [libSQL Database (message storage)]
    |                   |                 |-- enables --> [Person Slug System]
    |                   |                 |-- enables --> [Full-Text Search (FTS5)]
    |                   |                 |-- enables --> [Vector Embeddings + Search]
    |                   |                 |-- feeds --> [Texting Agent Context]
    |-- enables --> [Profile/Post Extraction]
    |                   |-- feeds --> [libSQL Database (post storage)]
    |                   |-- feeds --> [Media Extraction]
    |-- enables --> [Message Sending (after approval)]
    |-- enables --> [Media Extraction]
    |                   |-- writes --> [Append-Only Media Directory]

[Person Slug System]
    |-- enables --> [Per-Person Markdown Dossiers]
    |                   |-- enables --> [Git-Backed Memory Rollback]
    |                   |-- enables --> [User-Editable Memory UI]
    |                   |-- feeds --> [Texting Agent Context]
    |-- enables --> [Username/Name Mapping in DB]

[Texting Agent (LLM thread per person)]
    |-- requires --> [libSQL Database (message history)]
    |-- requires --> [Per-Person Markdown Dossiers]
    |-- requires --> [Prompt Caching Architecture]
    |-- uses -----> [Vector + Full-Text Search (context retrieval)]
    |-- uses -----> [Context Compaction (/response/compact)]
    |                   |-- triggers -> [Memory File Re-Read]
    |-- produces --> [Response Drafts (2-3 options)]
                        |-- uses -----> [Communication Style Files]
                        |-- feeds --> [Human-in-the-Loop Approval UI]
                        |                   |-- on approve --> [Device Control Agent sends]
                        |                   |-- on edit ----> [User modifies, then sends]
                        |                   |-- on dismiss -> [Draft discarded]
                        |-- feeds --> [YOLO Mode Auto-Send]
                                        |-- requires --> [Confidence Score > Threshold]
                                        |-- requires --> [LLM Safety Filter Pass]
                                        |-- on pass ---> [Device Control Agent sends]
                                        |-- on fail ---> [Falls back to approval queue]

[Desktop App Shell (Tauri/Electron)]
    |-- wraps ----> [Python Backend (FastAPI)]
    |-- wraps ----> [PWA Frontend (Vite + shadcn/ui)]
    |-- provides -> [System Tray Controls]
    |-- provides -> [Auth Token Generation]
    |-- bundles --> [ADB Binaries]
    |-- provides -> [Setup Wizard]

[PWA Frontend]
    |-- displays -> [Chat List View (pending drafts)]
    |-- displays -> [Draft Review/Approval Interface]
    |-- displays -> [Memory Editor (markdown files)]
    |-- displays -> [Git History / Rollback UI]
    |-- displays -> [Settings (allowlist, YOLO config)]
```

### Dependency Notes

- **Message Reading requires Device Control Agent:** Cannot extract messages without ADB + accessibility tree access via droidrun. This is the foundational capability everything else builds on.
- **Texting Agent requires Database + Memory Files:** The texting agent needs both the message database (for conversation history retrieval) and markdown dossiers (for stable personality/fact context) to generate quality, contextual drafts. Without both, responses are generic.
- **YOLO Mode requires Approval Workflow first:** Build the approval workflow first, then layer YOLO mode on top as an opt-in override. Users need to see and trust the bot's draft quality before enabling auto-send. Shipping YOLO without a preceding manual phase is reckless.
- **Communication Style Matching requires Memory System:** The `me/communication_style.md` and per-person `specific_communication_style.md` files must exist and be populated before the texting agent can match tone. Requires some conversation history to extract patterns from.
- **Git-Backed Rollback requires Per-Person Dossiers:** Cannot version-control what does not exist yet. Dossier creation must precede git tracking.
- **Context Compaction requires Memory Files:** The value of compaction depends on being able to re-read markdown dossiers after the thread is compressed. Without dossiers, compaction loses accumulated knowledge.
- **Desktop Packaging requires everything else working:** This is the last mile -- bundle a proven, working system into an installable package. Do not invest in packaging until the core loop is validated.
- **Vector Search enhances but does not block Texting Agent:** The texting agent can function with just recent messages in the context window. Vector search adds retrieval of older, relevant messages but is not required for MVP.

## MVP Definition

### Launch With (v1)

Minimum viable product -- validate that an autonomous texting bot with memory is useful and that the core loop works.

- [ ] **Device control agent reads messages from 2-3 apps** (Tinder + WhatsApp minimum) -- validates ADB-based message extraction reliability
- [ ] **Messages stored in libSQL with person slug tracking** -- validates the data pipeline and identity system
- [ ] **Per-person markdown memory (important_facts + communication_style minimum)** -- validates that memory makes responses feel personal (start with 2 of 7 file types)
- [ ] **Texting agent generates 2-3 draft responses per conversation** -- validates AI response quality and tone variety
- [ ] **Human-in-the-loop approval workflow** (approve/edit/dismiss) -- validates the core UX interaction pattern
- [ ] **Device control agent sends approved messages** -- closes the loop from read to respond
- [ ] **App allowlist** -- minimum safety boundary, non-negotiable
- [ ] **Basic chat list PWA UI** -- functional, showing conversations with pending draft badges
- [ ] **Prompt caching architecture** -- must be designed in from day one; retrofitting prompt structure is a rewrite
- [ ] **Basic auth** (hardcoded token for developer testing, proper JWT flow later) -- minimum security

### Add After Validation (v1.x)

Features to add once the core read-draft-approve-send loop is proven.

- [ ] **Full markdown dossier system** (all 7 file types per person) -- trigger: users confirm the bot benefits from deeper context about people
- [ ] **Vector search + full-text search for old messages** -- trigger: conversations exceed context window limits and responses lose context
- [ ] **YOLO mode with confidence gate + LLM safety filter** -- trigger: users trust the bot enough to want auto-send for low-stakes conversations
- [ ] **Git-backed memory rollback with UI** -- trigger: users report the agent making incorrect memory updates they want to undo
- [ ] **Communication style matching refinement** -- trigger: users report the bot "doesn't sound like me" in specific ways they can articulate
- [ ] **Additional app support** (Bumble, Hinge, Instagram DMs, Facebook Messenger, iMessage/SMS) via new App Cards -- trigger: users request specific apps
- [ ] **User-editable memory UI** (view and edit markdown files in-browser) -- trigger: users want to correct what the bot knows without editing files on disk
- [ ] **Context compaction** (OpenAI /response/compact + memory re-read) -- trigger: long conversations approaching context limits
- [ ] **Media extraction and storage** -- trigger: users want to reference profile photos without re-opening dating apps
- [ ] **Post/profile extraction** from dating apps -- trigger: users want the bot to incorporate profile information into responses
- [ ] **Proper JWT auth flow** (temp token URL from system tray, exchange for refresh + auth tokens) -- trigger: moving beyond developer-only usage

### Future Consideration (v2+)

Features to defer until product-market fit is established.

- [ ] **Desktop app packaging** (Tauri with bundled ADB + Python backend) -- defer because early adopters can run from source; packaging is expensive development and can wait until the product is validated with technical users
- [ ] **Guided setup wizard** for ADB/USB debugging -- defer alongside desktop packaging
- [ ] **System tray operation** with background process management -- defer alongside desktop packaging
- [ ] **Stealth behavior per-app tuning** (app-specific timing profiles, varied interaction patterns) -- defer until ban detection is actually observed as a problem
- [ ] **Community App Cards contribution system** -- defer until user base exists to contribute
- [ ] **Group chat support** -- defer indefinitely; fundamentally different problem requiring different architecture

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| Message reading/extraction via ADB | HIGH | HIGH | P1 |
| AI response draft generation (2-3 options) | HIGH | MEDIUM | P1 |
| Human-in-the-loop approval (approve/edit/dismiss) | HIGH | MEDIUM | P1 |
| Message sending via device control | HIGH | MEDIUM | P1 |
| App allowlist | HIGH | LOW | P1 |
| libSQL message/person storage | HIGH | MEDIUM | P1 |
| Person slug identity tracking | HIGH | LOW | P1 |
| Prompt caching architecture | MEDIUM | MEDIUM | P1 |
| Basic chat list PWA UI | HIGH | MEDIUM | P1 |
| Per-person markdown memory (basic: 2 files) | HIGH | MEDIUM | P1 |
| Full dossier system (all 7 file types) | MEDIUM | MEDIUM | P2 |
| Vector + full-text search on messages | MEDIUM | HIGH | P2 |
| YOLO mode + confidence gate + safety filter | MEDIUM | HIGH | P2 |
| Communication style matching | MEDIUM | MEDIUM | P2 |
| Git-backed rollback + UI | MEDIUM | LOW | P2 |
| User-editable memory UI | MEDIUM | MEDIUM | P2 |
| Context compaction + memory re-read | MEDIUM | MEDIUM | P2 |
| Multi-app support (5+ apps via App Cards) | MEDIUM | HIGH | P2 |
| Media extraction and storage | LOW | MEDIUM | P2 |
| Post/profile extraction | LOW | HIGH | P2 |
| Proper JWT auth flow | MEDIUM | MEDIUM | P2 |
| Desktop packaging (Tauri + bundled ADB) | HIGH | HIGH | P3 |
| Guided setup wizard | HIGH | MEDIUM | P3 |
| System tray operation | MEDIUM | MEDIUM | P3 |
| Stealth behavior per-app tuning | LOW | MEDIUM | P3 |

**Priority key:**
- P1: Must have for launch -- the core read-draft-approve-send loop with basic memory
- P2: Should have, add once core loop is validated with real conversations
- P3: Nice to have, required for non-technical user audience but defer until product-market fit

## Competitor Feature Analysis

| Feature | YourMove AI | Winggg | CupidBot | FireTexts | OxMarco/AI-dating-helper (OSS) | TextingBot (Our Approach) |
|---------|-------------|--------|----------|-----------|-------------------------------|---------------------------|
| **Message generation** | 3 openers from profile screenshot upload | Context-aware replies from conversation analysis | Automated replies in 100+ tone presets | Screenshot-based reply suggestions trained by dating coach | Fully automated GPT responses, no user choice | 2-3 drafts with different tones per conversation, context-aware from full message history + per-person memory dossier |
| **Device automation** | None (manual copy-paste) | None (manual copy-paste) | Yes (cloud-based, method opaque) | None (manual copy-paste) | Yes (Tinder/Grindr API-based, fragile) | Yes (ADB + accessibility tree via droidrun, works with ANY Android app, stealth behavior built in) |
| **Memory / context** | None (stateless per request) | Current conversation only | Unknown (proprietary) | None (stateless per request) | Basic conversation threading, no persistent memory | Hybrid: libSQL vector DB for all messages + per-person markdown dossiers with 7 knowledge categories, git-backed |
| **User approval** | N/A (suggestions only, user copy-pastes) | N/A (suggestions only, user copy-pastes) | None (fully automated, no oversight) | N/A (suggestions only) | None (fully automated, no safety) | Approve/edit/dismiss workflow as default, YOLO mode as opt-in with two-layer safety |
| **Safety guardrails** | N/A | N/A | Claims "account won't be banned" with no evidence | N/A | Disclaimer: "educational purposes only" | App allowlist + confidence gate + LLM safety filter + StealthDriver (Bezier swipes, randomized taps, word-by-word typing with delays) |
| **Privacy** | Cloud SaaS (conversations sent to servers) | Cloud SaaS | Cloud SaaS | Cloud SaaS | Local (open source) | Local-only, no cloud, no data sharing, no telemetry |
| **Multi-app** | Cross-platform suggestions (manual) | Any dating/messaging app (manual paste) | Tinder, Bumble, Hinge | Any (via screenshot upload) | Tinder + Grindr only | Any Android app via accessibility tree + App Cards |
| **Pricing** | Free tier + $1.50-3.75/week premium | Free tier + $2.99/week to $44.99/6mo | $15/month | Subscription model | Free (open source) | Free/open source, user pays only for own ChatGPT subscription |
| **Personality/style matching** | Generic NLP fine-tuning | "Your natural tone" claim, no user control | 100+ preset tones (generic) | "Dating coach trained" (generic) | None | Explicit `me/communication_style.md` + per-person `specific_communication_style.md`, fully user-editable |
| **Date scheduling** | No | Suggests transitions to IRL | Google/Apple Calendar integration | No | No | Bot drafts messages proposing dates; no calendar integration (anti-feature) |

### Key Competitive Insights

1. **No existing competitor combines device control + deep memory + user approval.** CupidBot has device control but no memory or approval. YourMove/Winggg have decent suggestions but no automation. OxMarco/AI-dating-helper has automation but no memory or safety. TextingBot uniquely fills the intersection.

2. **The "sounds like you" problem is unsolved by competitors.** Every competitor claims tone matching but uses generic approaches (preset tones, implicit NLP). TextingBot's explicit, user-editable communication style files give users direct, transparent control over their voice. This is the difference between "AI-sounding" and "me-sounding."

3. **Privacy is an underexploited competitive angle.** With the 2025 Norton survey showing 60% of daters believe they have had AI-written conversations, and romance scams up 20% in Q1 2025, there is growing anxiety about where dating conversation data goes. A local-only tool that never phones home has a genuine trust advantage.

4. **Human-in-the-loop is the right trust bridge.** CupidBot's fully automated approach (no oversight) and YourMove's fully manual approach (copy-paste suggestions) are both suboptimal extremes. The approve/edit/dismiss workflow with opt-in YOLO is the correct middle ground that builds trust incrementally.

5. **Memory depth is the long-term competitive moat.** Per-person dossiers with facts, personality, preferences, communication style, and important dates create responses that measurably improve over time. The longer a user relies on TextingBot, the harder it is to switch to a competitor that starts from zero context. This is defensible in a way that "better prompts" is not.

6. **Stealth behavior is necessary but not sufficient.** DroidRun's StealthDriver (Bezier curves, word-by-word typing, randomized coordinates) provides the technical foundation for avoiding ban detection, but dating apps are increasingly sophisticated. This area will need ongoing refinement based on real-world ban reports. Do not over-invest upfront; instead build telemetry to detect when bans happen and iterate.

## Sources

- [Best AI Dating Assistant Tools (2026 Guide) - TheAISurf](https://theaisurf.com/ai-dating-assistant-tools/) -- Comprehensive comparison of 20+ tools (MEDIUM confidence)
- [YourMove AI](https://www.yourmove.ai) -- Feature details and pricing (MEDIUM confidence)
- [Winggg](https://winggg.com/) -- Feature details, pricing, claims (MEDIUM confidence)
- [CupidBot](https://cupidbot.ai/) -- Automation features, pricing, safety claims (MEDIUM confidence)
- [CupidBot review - VidaSelect](https://www.vidaselect.com/cupidbot-ai-review) -- Independent review of CupidBot claims (MEDIUM confidence)
- [FireTexts](https://firetexts.com/) -- Feature details (MEDIUM confidence)
- [OxMarco/AI-dating-helper on GitHub](https://github.com/OxMarco/AI-dating-helper) -- Open source automation implementation reference (HIGH confidence, source code)
- [Known uses voice AI for dating - TechCrunch](https://techcrunch.com/2025/12/19/known-uses-voice-ai-to-help-you-go-on-more-in-person-dates/) -- Industry voice AI trends (MEDIUM confidence)
- [AI Chatfishing and Consent Gap - Swiss Institute of AI](https://siai.org/memo/2025/10/202510282520) -- Safety, ethics, disclosure requirements (MEDIUM confidence)
- [Memoria: Scalable Agentic Memory Framework - arXiv 2512.12686](https://arxiv.org/html/2512.12686v1) -- Academic validation of dual-memory architecture, 38.7% inference time reduction (HIGH confidence)
- [Mem0: Production-Ready AI Agents with Long-Term Memory - arXiv 2504.19413](https://arxiv.org/abs/2504.19413) -- Memory system design patterns for production agents (HIGH confidence)
- [Human-in-the-loop automation patterns - Zapier](https://zapier.com/blog/human-in-the-loop/) -- Approve/edit/reject workflow standards (MEDIUM confidence)
- [Human-in-the-loop - LangChain docs](https://docs.langchain.com/oss/python/langchain/human-in-the-loop) -- Implementation patterns for agent approval workflows (HIGH confidence, official docs)
- [DroidRun StealthDriver source code](/home/sb1/repos/textingbot/references/droidrun/droidrun/tools/driver/stealth.py) -- Bezier curves, word-by-word typing, randomized delays (HIGH confidence, source code)
- [DroidRun StealthUIState source code](/home/sb1/repos/textingbot/references/droidrun/droidrun/tools/ui/stealth_state.py) -- Randomized tap coordinates within element bounds (HIGH confidence, source code)
- [DroidRun App Cards documentation](/home/sb1/repos/textingbot/references/droidrun/docs/v5/features/app-cards.mdx) -- Per-app guidance system for agent navigation (HIGH confidence, official docs)
- [Dating Sites That Combat Bots - DatingNews](https://www.datingnews.com/daters-pulse/dating-sites-without-bots-and-fake-profiles/) -- Anti-bot detection landscape and dating app security (MEDIUM confidence)
- [AI Guardrails in Agentic Systems - AltexSoft](https://www.altexsoft.com/blog/ai-guardrails/) -- Confidence scoring and safety filter patterns (MEDIUM confidence)
- [Persistent memory with markdown files - Medium](https://medium.com/@paulotenorio/how-i-gave-my-ai-assistant-persistent-memory-using-nothing-but-markdown-files-ead91f659e57) -- Markdown memory pattern validation (LOW confidence, single source blog post)
- [Memory in AI Agents survey - leoniemonigatti.com](https://www.leoniemonigatti.com/blog/memory-in-ai-agents.html) -- Overview of memory approaches in agent systems (MEDIUM confidence)
- [PROJECT.md](/home/sb1/repos/textingbot/.planning/PROJECT.md) -- Project requirements and constraints (HIGH confidence, primary source)
- [ROUGH_IDEA_20260222.md](/home/sb1/repos/textingbot/docs/ROUGH_IDEA_20260222.md) -- Original product vision (HIGH confidence, primary source)

---
*Feature research for: Autonomous AI-powered texting bot with Android device control*
*Researched: 2026-02-22*
