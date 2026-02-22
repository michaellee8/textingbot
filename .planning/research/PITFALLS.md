# Pitfalls Research

**Domain:** Autonomous Android texting bot with AI conversation management
**Researched:** 2026-02-22
**Confidence:** MEDIUM-HIGH (verified against official docs, source code, and community reports)

## Critical Pitfalls

### Pitfall 1: ChatGPT Subscription Cannot Power a Standalone Third-Party App

**What goes wrong:**
The project assumes GPT-5.3-codex can be accessed "via ChatGPT subscription OAuth" to reduce cost and let users reuse their subscriptions. This is architecturally impossible. OpenAI's Apps SDK (MCP-based) works in the opposite direction: ChatGPT calls YOUR tools, not the other way around. A standalone Python backend cannot make model inference calls billed to a user's ChatGPT Plus/Pro subscription. The ChatGPT subscription and OpenAI API are completely separate billing systems. OpenAI's terms explicitly prohibit buying, selling, or transferring API keys between parties.

**Why it happens:**
Confusion between the OpenAI Apps SDK (which lets ChatGPT invoke third-party MCP servers) and direct API access. Custom GPTs can use user subscription credits because they run INSIDE ChatGPT -- a standalone desktop app cannot.

**How to avoid:**
Accept that direct OpenAI API billing is required. Budget accordingly. As of February 2026, GPT-5.3-codex API pricing has not been released yet (rolling out in coming weeks), but GPT-5.2-codex pricing was $1.75/1M input tokens and $14.00/1M output tokens. With prompt caching (50% discount on cached input tokens), costs can be managed, but this is not "free via subscription." Consider:
- Using `gpt-5.2-codex` or a smaller model for the texting agent (cheaper, adequate for conversation)
- Reserving expensive models only for complex reasoning tasks
- Implementing strict token budgets per conversation per day
- Allowing users to provide their own API keys (with clear security warnings)

**Warning signs:**
- Any architecture document referencing "ChatGPT subscription OAuth" for model inference
- Attempting to implement ChatGPT OAuth flow and finding no endpoint for completions/responses
- OpenAI community forum posts confirming this is not possible

**Phase to address:**
Phase 1 (Foundation) -- this is a core architectural constraint that changes the entire cost model. Must be resolved before any development begins.

**Confidence:** HIGH -- verified via OpenAI official docs, Apps SDK documentation, and OpenAI community moderator responses.

**Sources:**
- [OpenAI Apps SDK Authentication](https://developers.openai.com/apps-sdk/build/auth/)
- [OpenAI Community: Apps using user subscription](https://community.openai.com/t/is-it-possible-for-apps-to-use-the-model-from-users-subscription-directly-like-custom-gpts-do/1367750)
- [ChatGPT Plus vs API billing](https://help.openai.com/en/articles/9039756-billing-settings-in-chatgpt-vs-platform)

---

### Pitfall 2: LLM Cost Explosion from Poor Prompt Caching Architecture

**What goes wrong:**
Without deliberate prompt prefix stabilization, every LLM call recomputes the full context from scratch. For a texting bot managing 10+ conversations with memory files, this means re-processing system prompts, tool definitions, persona instructions, and memory context on every single turn. At $1.75/1M input tokens (GPT-5.2-codex), a naive implementation could cost $5-20/day for an active user. With 50% cached token discount, the same workload could cost $2.50-10/day -- but only if caching actually hits.

**Why it happens:**
Developers treat prompts as templates with dynamic content sprinkled throughout. OpenAI prompt caching requires an EXACT prefix match on the first ~256 tokens (hash-based routing), with the full cached prefix needing to be 1024+ tokens and match exactly. Inserting a timestamp, conversation name, or dynamic variable early in the prompt invalidates the entire cache. The cache evicts after 5-10 minutes of inactivity (up to 1 hour), or 24 hours with extended retention.

**How to avoid:**
1. Structure ALL prompts with a stable prefix pattern:
   ```
   [System instructions - STATIC] -> [Tool definitions - STATIC] -> [Persona/style - STATIC per user] -> [Per-person memory files - changes slowly] -> [Recent messages - changes every turn]
   ```
2. Use `prompt_cache_key` parameter to influence routing -- keep each unique prefix+key combination under 15 RPM to avoid cache overflow
3. Use the Responses API with `previous_response_id` chaining, which provides 40-80% better cache utilization than Chat Completions because raw chain-of-thought tokens get persisted between turns
4. Set `prompt_cache_retention` to `24h` on the Responses API for extended cache retention
5. Monitor `cached_tokens` in usage responses -- if this stays at 0, caching is broken
6. Design memory markdown files to be append-mostly, not rewritten each turn

**Warning signs:**
- `cached_tokens` consistently returning 0 in API responses
- API costs significantly higher than expected (compare cached vs uncached token counts)
- Prompt templates that insert dynamic content before static instructions
- Different tool orderings across requests for the same agent type

**Phase to address:**
Phase 1 (Foundation) -- prompt structure must be designed from day one. Retrofitting caching into an existing prompt architecture requires rewriting all LLM integration code.

**Confidence:** HIGH -- verified against [OpenAI Prompt Caching docs](https://developers.openai.com/api/docs/guides/prompt-caching/) and [Prompt Caching 201 cookbook](https://developers.openai.com/cookbook/examples/prompt_caching_201/).

---

### Pitfall 3: ADB Connection Fragility Causing Silent Bot Failures

**What goes wrong:**
ADB connections over USB drop silently and frequently. The device shows as "offline" or "unauthorized" after: screen lock timeout, USB cable wiggle, phone restart, system update, USB power management on the host computer, or the Android "Revoke USB debugging authorizations" prompt appearing. DroidRun's `AndroidDriver` calls `ensure_connected()` before each operation, but this only checks its internal `_connected` flag -- it does not verify the ADB connection is actually alive. The `StateProvider` retries 3 times with 0.5s delays, but this won't help if the USB connection itself is broken.

**Why it happens:**
ADB was designed for development/debugging sessions, not 24/7 persistent automation. USB connections are inherently unreliable for long-running processes. Android actively revokes ADB authorization after certain events (screen lock, USB reconnect) unless the user checked "Always allow from this computer." DroidRun is designed for single-task execution, not persistent bot operation.

**How to avoid:**
1. Implement a dedicated ADB health monitor that runs `adb devices` periodically (every 30s) and checks for device state transitions (device -> offline -> unauthorized)
2. Build an automatic reconnection loop with exponential backoff
3. Add a "device connection status" indicator in the UI that shows real-time connection health
4. During setup wizard, explicitly guide users to check "Always allow from this computer" when the USB debugging authorization dialog appears
5. Detect and alert on USB power management settings (Windows USB selective suspend, macOS USB power saving)
6. Consider disabling screen lock timeout on the Android device or using `adb shell svc power stayon true`
7. Wrap ALL droidrun operations in a try/except for `DeviceDisconnectedError` (which droidrun's StateProvider already propagates) with automatic reconnection

**Warning signs:**
- Bot "stops working" after 30-60 minutes with no error messages
- Device shows as "offline" in `adb devices` output
- Operations succeed in testing but fail in real use (testing sessions are shorter)
- Users reporting "it was working yesterday"

**Phase to address:**
Phase 2 (Device Control) -- must be built into the device control agent wrapper, not bolted on later. The persistent operation loop IS the product; single-task droidrun execution is just the primitive.

**Confidence:** HIGH -- verified by reading droidrun source code (`AndroidDriver`, `StateProvider`, `PortalClient`) and [Android ADB documentation](https://developer.android.com/tools/adb).

---

### Pitfall 4: Context Window Exhaustion in Long Conversations

**What goes wrong:**
Dating app conversations can span weeks or months. A single conversation thread accumulates messages that exceed any model's context window. Without proper compaction, the texting agent either: (a) crashes with a context length error, (b) silently truncates early messages losing critical context about the person, or (c) the per-turn cost becomes prohibitive as the full history is sent every time. The project mentions OpenAI's `/response/compact` but the implementation details are subtle and error-prone.

**Why it happens:**
Developers build for the happy path (short conversations) and the context window seems huge initially. GPT-5.3-codex likely has a very large context window, but with memory files + tool definitions + system prompt + conversation history, it fills faster than expected. Each person's memory files (important_facts, personality, preferences, communication_style, etc.) consume tokens too.

**How to avoid:**
1. Use server-side compaction: set `context_management.compact_threshold` to ~80% of context window in Responses API calls. This automatically triggers compaction before overflow.
2. After compaction, re-inject memory markdown files into the conversation. The compaction produces an opaque, encrypted item that carries forward essential context, but memory files need explicit re-reading since they were part of the original context that got compacted.
3. Never manually prune the compaction output -- pass it as-is to the next Responses call.
4. Design the texting agent to use `previous_response_id` chaining for each person's conversation thread, which lets the Responses API manage state server-side.
5. Implement a "conversation summarizer" that periodically updates the per-person memory files with newly extracted facts, so that even after aggressive compaction, the important context is preserved in the markdown files.
6. Track token counts per conversation and alert when approaching 50% of context window (before compaction kicks in).

**Warning signs:**
- API errors about context length
- Texting agent "forgetting" things discussed earlier in a conversation
- Increasing API costs over time for the same conversation
- Memory files not being updated with new facts (relying solely on conversation history)

**Phase to address:**
Phase 3 (Texting Agent) -- must be designed into the conversation management architecture from the start. The memory file update cycle and compaction strategy are tightly coupled.

**Confidence:** HIGH -- verified against [OpenAI Compaction docs](https://developers.openai.com/api/docs/guides/compaction/) and [Compact endpoint reference](https://developers.openai.com/api/reference/resources/responses/methods/compact/).

---

### Pitfall 5: Dating App Detection and Account Banning

**What goes wrong:**
Tinder, Bumble, Hinge, and other dating apps actively detect and ban automated accounts. Detection mechanisms include: abnormal interaction timing patterns, accessibility service detection, unusual API call patterns from the app, behavioral fingerprinting (consistent swipe patterns, inhuman response times, 24/7 activity), and cross-platform identity graphs (Tinder's parent company Match Group runs Hinge and uses shared "Identity Graph" to ban across all their apps simultaneously). A ban is devastating -- users lose their matches, conversations, and social proof.

**Why it happens:**
Dating apps invest heavily in anti-bot measures because bots degrade user experience and threaten their business model. ADB-based automation is detectable via multiple signals:
- The DroidRun Portal app being installed on the device
- Accessibility service being active (some apps check this)
- Typing patterns being too consistent even with StealthDriver's word-by-word delays
- Response times being unnaturally fast or consistent
- Activity patterns not matching human behavior (active at 3 AM, responding to every match within seconds)

**How to avoid:**
1. Use DroidRun's StealthDriver for all interactions (curved Bezier swipes, word-by-word typing with random delays) -- this is already in the codebase
2. Add human-like timing variance: random delays (30s-5min) before responding to messages, variable session lengths, "offline" periods
3. Never respond faster than a human could read and type -- add minimum delay proportional to message length
4. Implement activity scheduling: only operate during waking hours, with variable start/end times
5. Do NOT install unnecessary automation apps on the dating device -- keep DroidRun Portal as the only extra app
6. Rate-limit swiping and messaging per platform (Tinder: ~100 right swipes/day, message 10-15 matches/day)
7. Build per-app behavior profiles via App Cards that encode safe interaction rates
8. Add a "caution mode" that reduces automation speed when detecting unusual app behavior (CAPTCHAs, verification prompts)
9. Warn users prominently that automation risks account bans -- make this clear in onboarding

**Warning signs:**
- Accounts being shadowbanned (matches drop to near-zero)
- "Your account has been flagged" notices
- CAPTCHA prompts appearing frequently
- Match quality suddenly dropping (algorithmic penalty)
- Account suspension emails from dating platforms

**Phase to address:**
Phase 2 (Device Control) for the stealth interaction layer, Phase 4 (YOLO Mode) for automated response timing. This is an ongoing concern that needs monitoring infrastructure.

**Confidence:** MEDIUM -- based on community reports and dating app automation ecosystem analysis. Specific detection mechanisms are not publicly documented by the platforms, but patterns are well-established in the automation community.

**Sources:**
- [Tinder identity verification](https://techcrunch.com/2025/10/22/tinder-will-require-new-users-in-the-us-to-verify-their-identity-with-a-selfie/)
- [Dating sites combating bots](https://www.datingnews.com/daters-pulse/dating-sites-without-bots-and-fake-profiles/)
- [Tinder unban guide](https://datingzest.com/unbanned-from-tinder/)

---

### Pitfall 6: Accessibility Tree Parsing Failures Across Different Apps

**What goes wrong:**
The device control agent reads messages by parsing the Android accessibility tree. Different messaging apps structure their UI trees differently, and the same app can change its UI structure across updates. Specific failure modes:
- **RecyclerView/LazyColumn**: Chat messages in a scrollable list only expose items currently rendered on screen. Off-screen messages are not in the accessibility tree at all. The agent must scroll to read the full conversation, but doesn't know how far to scroll.
- **Custom views**: Some apps use custom rendering (Canvas-based) that produces no accessibility nodes. Instagram stories, Tinder card stacks, and Bumble photo carousels may have minimal accessibility markup.
- **Overlay dialogs**: Popups, tooltips, permission dialogs, and in-app notifications occlude the UI and change the accessibility tree unexpectedly.
- **Dynamic content**: Messages with "Read more" truncation, expanding media, and lazy-loaded images change the tree structure after initial render.
- **Different locales**: Apps may render differently based on language settings, changing text labels the agent relies on.

**Why it happens:**
DroidRun's `ConciseFilter` filters based on screen bounds and minimum element size, which handles most cases. But it cannot solve fundamental issues like content not being in the accessibility tree at all (off-screen RecyclerView items) or apps using non-standard rendering. App Card guidance helps but must be maintained per-app and per-app-version.

**How to avoid:**
1. Write App Cards for every target app (Tinder, Bumble, Hinge, WhatsApp, Instagram, Facebook, iMessage/SMS) that document:
   - How to navigate to conversation list
   - How to identify new messages
   - How messages are structured in the accessibility tree
   - App-specific quirks (swipe gestures, card stacks, etc.)
2. Implement a "scroll-and-collect" pattern: scroll through a conversation incrementally, collecting messages at each scroll position, deduplicating by content/timestamp
3. Use screenshot + vision model as fallback when accessibility tree parsing fails (droidrun supports sending screenshots to the manager agent)
4. Build regression tests: capture accessibility tree snapshots from each app and verify parsing still works after app updates
5. Implement an "unrecognized UI" detector: if the agent cannot find expected elements after 3 attempts, pause and alert the user rather than taking random actions
6. Track app versions and maintain compatibility notes per version

**Warning signs:**
- Agent extracting duplicate messages (scroll-and-collect deduplication failure)
- Missing messages in the database that the user can see on screen
- Agent getting "stuck" on a screen it doesn't recognize
- Inconsistent behavior after an app update on the phone

**Phase to address:**
Phase 2 (Device Control) -- App Cards and the message extraction pipeline are foundational. Expect ongoing maintenance as apps update.

**Confidence:** HIGH -- verified by reading droidrun source code (`ConciseFilter`, `StateProvider`, `AndroidDriver`) and [Android RecyclerView accessibility docs](https://developer.android.com/reference/android/support/v7/widget/RecyclerViewAccessibilityDelegate).

---

## Technical Debt Patterns

Shortcuts that seem reasonable but create long-term problems.

| Shortcut | Immediate Benefit | Long-term Cost | When Acceptable |
|----------|-------------------|----------------|-----------------|
| Hardcoding app-specific selectors instead of using App Cards | Faster initial development for one app | Every app update breaks selectors; no reuse across apps | Never -- App Cards are the right abstraction from day one |
| Using Chat Completions API instead of Responses API | Simpler integration, more familiar | Lose previous_response_id chaining, 40-80% worse cache utilization, no server-side compaction | Never -- Responses API is strictly better for this use case |
| Storing conversation state only in LLM thread (no memory files) | Simpler architecture, fewer moving parts | Context window overflow destroys all conversation memory; no user visibility into what bot "knows" | Never -- memory files are the durable layer |
| Single monolithic prompt for all conversations | Simpler prompt management | Cache invalidation on any change; no per-person customization | Only in earliest prototype (Phase 1 spike) |
| Skipping git integration for memory files | Simpler file management | No rollback for agent mistakes; users cannot audit changes | Never -- git is cheap insurance against AI mistakes |
| Bundling Python as-is instead of using PyInstaller/cx_Freeze | Faster dev iteration | Users must install Python; path issues; version conflicts; massive install size | Only during development; packaging is Phase 5+ |

## Integration Gotchas

Common mistakes when connecting to external services.

| Integration | Common Mistake | Correct Approach |
|-------------|----------------|------------------|
| OpenAI Responses API | Creating a new response for each turn instead of chaining with `previous_response_id` | Use `previous_response_id` to chain conversation turns; this preserves server-side state and improves caching |
| OpenAI Compaction | Manually pruning the compacted output or injecting items before the compaction token | Pass compacted output as-is; only re-inject memory files AFTER the compaction item in the conversation |
| ADB/droidrun Portal | Assuming TCP connection mode is always available | Portal client supports TCP (fast) and content provider (slow, fallback). Always handle TCP unavailability gracefully. Test with both modes. |
| libSQL vector search | Creating HNSW DiskANN indexes on large tables without testing index creation time | Index creation can take HOURS on large datasets. Use compression (`compress_neighbors = float8`) and limit `max_neighbors` (20 is sufficient). Test with realistic data volumes. |
| libSQL vector search | Expecting multiple distance metrics | Only cosine similarity is currently supported. Design embeddings accordingly. |
| Git operations on memory files | Running git operations concurrently from multiple agent instances | Use a file lock or queue for git operations. Two agents committing simultaneously will corrupt the repo. |
| DroidRun StealthDriver | Assuming stealth typing works with all text input fields | StealthDriver uses the Portal keyboard app for input. Some apps intercept keyboard input differently. Test text input on each target app. |

## Performance Traps

Patterns that work at small scale but fail as usage grows.

| Trap | Symptoms | Prevention | When It Breaks |
|------|----------|------------|----------------|
| Loading ALL messages for a person into LLM context | Works for first few days of conversation | Use vector search + full-text search to retrieve only relevant messages; include only last N messages directly | After ~200 messages per person (~50K tokens) |
| Storing embeddings inline in messages table | Simple schema, one table | Store embeddings in a separate table with foreign key; libSQL vector indexes add significant storage overhead (3.5MB -> 50MB reported) | After ~10K messages total |
| Re-reading all memory files on every agent turn | Ensures freshness | Cache memory file contents in-process; only re-read after compaction or explicit memory update | After 5+ people with large memory files (~20KB+ each) |
| Git commit on every single memory file change | Maximum granularity for rollback | Batch commits: commit once per agent "session" (one response cycle), not per file write | After weeks of operation; git history becomes unwieldy |
| Full accessibility tree parsing on every screen check | Simple and complete | Use the concise filter (already in droidrun) and cache the last known state; only re-parse on detected screen change | With complex apps that have 500+ UI nodes |
| Running device control agent and texting agent in same Python process without async isolation | Simpler deployment | Use separate async task groups or even separate processes with IPC; a slow LLM call should never block device polling | When managing 3+ active conversations simultaneously |

## Security Mistakes

Domain-specific security issues beyond general web security.

| Mistake | Risk | Prevention |
|---------|------|------------|
| Storing OpenAI API key in plaintext on disk or in the database | Key theft allows unlimited API billing to user's account | Use OS keychain (keyring library on Python) or encrypted file with user's master password. Never log the key. |
| JWT signed with weak/hardcoded secret | Attacker on local network can forge auth tokens and control the bot | Generate a random 256-bit secret on first run, store in OS keychain. Use RS256 (asymmetric) if feasible. |
| Temp token URL transmitted over HTTP on local network | Network sniffing captures the auth URL; attacker gains full access | Even on localhost, use HTTPS with a self-signed certificate. For LAN access, warn users prominently about the risk. |
| Agent having DELETE permissions on database or media files | Hallucinating agent deletes conversation history or photos | Enforce append-only at the database driver level (not just prompt instructions). Use SQL triggers or views that block DELETE. |
| Memory files containing PII accessible to any local process | Privacy violation if device is compromised | Store memory directory with restrictive file permissions (700). Consider encrypting at rest with user passphrase. |
| No rate limiting on the local API server | Malicious script on same network can spam bot actions | Implement rate limiting even on localhost; the JWT auth helps but a stolen token could be abused |

## UX Pitfalls

Common user experience mistakes in this domain.

| Pitfall | User Impact | Better Approach |
|---------|-------------|-----------------|
| Requiring users to install ADB separately | Non-technical users cannot complete setup; 80%+ drop-off | Bundle ADB binaries in the desktop app package; autodetect device connection |
| Showing raw ADB errors in the UI | Users see "error: device unauthorized" with no context | Translate ADB errors to plain English: "Please unlock your phone and tap 'Allow' on the USB debugging prompt" |
| No indication of what the bot is "thinking" or doing | Users feel anxious about an autonomous agent acting on their behalf | Show real-time activity feed: "Reading messages from Sarah...", "Drafting response to Mike...", "Waiting for approval..." |
| Requiring app restarts to change settings | Disrupts workflow; users forget to restart | Hot-reload configuration where possible; at minimum, clearly indicate when restart is needed |
| YOLO mode with no safety explanation | Users enable it without understanding risks (wrong messages, account bans) | Require users to acknowledge risks before enabling YOLO; show a "what YOLO sent" review screen after first hour |
| Memory files only editable as raw markdown | Non-technical users don't understand markdown syntax | Provide structured form view for editing memory (fields for important_facts, personality, etc.) with markdown as "advanced" option |
| No way to see what the bot "knows" about a person at a glance | Users can't verify or correct the bot's understanding | Show a person summary card in the UI: key facts, personality notes, conversation stats |

## "Looks Done But Isn't" Checklist

Things that appear complete but are missing critical pieces.

- [ ] **ADB Setup Wizard:** Often missing handling for "device unauthorized" state, missing USB driver installation on Windows, missing "Allow USB debugging" dialog guidance, missing detection of USB cable quality issues (data vs charge-only cables)
- [ ] **Message Extraction:** Often missing deduplication logic for messages seen across multiple scroll positions, missing handling for "message deleted" scenarios, missing media message extraction (photos sent in chat), missing handling for message reactions/emoji responses
- [ ] **Prompt Caching:** Often missing monitoring of `cached_tokens` in production, missing alerting when cache hit rate drops below threshold, missing `prompt_cache_key` configuration for multi-user scenarios
- [ ] **Memory System:** Often missing conflict resolution when texting agent updates memory files while user is editing them in UI, missing validation that memory files don't exceed a reasonable size (will bloat context window), missing cleanup of stale short_term_facts
- [ ] **YOLO Mode:** Often missing the confidence gate implementation (just sends everything), missing the separate LLM safety filter call, missing per-app rate limiting, missing "undo send" mechanism for messages that were just sent
- [ ] **Desktop Packaging:** Often missing code signing (OS shows "unidentified developer" warnings), missing auto-update mechanism, missing graceful handling of Python process crashes, missing cleanup of orphaned ADB processes on app exit

## Recovery Strategies

When pitfalls occur despite prevention, how to recover.

| Pitfall | Recovery Cost | Recovery Steps |
|---------|---------------|----------------|
| API key exposed | LOW | Rotate key immediately on OpenAI dashboard. Review API usage for unauthorized charges. Generate new key and update app config. |
| Account banned on dating app | HIGH | Create new account (requires new phone number, possibly new device). All matches and conversations are lost. Consider whether the bot's behavior patterns need adjustment. No technical fix -- this is a permanent loss. |
| ADB connection drops during message send | MEDIUM | Device control agent should detect send failure and retry. If message was partially typed, clear the input field first. Check message was not double-sent. Mark message as "send uncertain" in UI. |
| Context window overflow crashes texting agent | LOW | Trigger manual compaction via `/responses/compact`. Re-inject memory files. Resume conversation. If compaction fails, start a new thread and load memory files + last N messages. |
| Memory file corruption by agent | LOW | `git log` to find last good commit. `git checkout` the corrupted files. Git-backed memory is specifically designed for this recovery. |
| libSQL database grows too large | MEDIUM | Run VACUUM. Review vector index configuration (compression, max_neighbors). Consider archiving old messages to a separate database. Monitor `.db` file size in health dashboard. |
| Desktop app crashes on startup | MEDIUM | Log Python backend startup separately. Most common cause: port already in use (previous instance didn't exit cleanly). Kill orphaned processes. Check ADB daemon state. Provide "reset to defaults" option. |

## Pitfall-to-Phase Mapping

How roadmap phases should address these pitfalls.

| Pitfall | Prevention Phase | Verification |
|---------|------------------|--------------|
| ChatGPT subscription misunderstanding | Phase 0 (Pre-development) | Verify API key authentication works with a test model call before writing any agent code |
| LLM cost explosion from broken caching | Phase 1 (Foundation) | Monitor `cached_tokens` in every API response; set up cost alerts on OpenAI dashboard; target >80% cache hit rate |
| ADB connection fragility | Phase 2 (Device Control) | Run bot for 8+ hours continuous; verify automatic reconnection after cable wiggle, screen lock, and device restart |
| Context window exhaustion | Phase 3 (Texting Agent) | Simulate 500+ message conversation; verify compaction triggers correctly and conversation quality doesn't degrade |
| Dating app account bans | Phase 2 (Device Control) + Phase 4 (YOLO) | Test with a throwaway account for 2 weeks; monitor for shadowban signals; verify timing randomization |
| Accessibility tree parsing failures | Phase 2 (Device Control) | Create App Cards for all target apps; run extraction tests against each app; verify after app updates |
| Agent coordination race conditions | Phase 3 (Texting Agent) | Simulate 5 simultaneous conversations with new messages arriving; verify no duplicate responses, no lost messages, no database conflicts |
| Memory system bloat | Phase 3 (Texting Agent) | After 30 days simulated operation, verify memory files stay under 10KB each; verify git repo size stays manageable |
| Desktop packaging failures | Phase 5 (Packaging) | Test on clean Windows/macOS/Linux installs with no development tools; verify ADB binaries bundle correctly; verify first-run experience |
| JWT/auth token security | Phase 1 (Foundation) | Security review of token generation, storage, and validation; verify tokens cannot be forged with known information |
| PWA on localhost limitations | Phase 1 (Foundation) | Verify service worker registration works on localhost; verify PWA install prompt appears; test on Chrome, Firefox, Edge |

## Sources

- [OpenAI Prompt Caching Guide](https://developers.openai.com/api/docs/guides/prompt-caching/) -- HIGH confidence
- [OpenAI Compaction Guide](https://developers.openai.com/api/docs/guides/compaction/) -- HIGH confidence
- [OpenAI Prompt Caching 201 Cookbook](https://developers.openai.com/cookbook/examples/prompt_caching_201/) -- HIGH confidence
- [OpenAI Apps SDK Authentication](https://developers.openai.com/apps-sdk/build/auth/) -- HIGH confidence
- [OpenAI Community: Apps using user subscription](https://community.openai.com/t/is-it-possible-for-apps-to-use-the-model-from-users-subscription-directly-like-custom-gpts-do/1367750) -- MEDIUM confidence
- [GPT-5.3-Codex pricing analysis](https://www.eesel.ai/blog/gpt-53-codex-pricing) -- MEDIUM confidence
- [Android ADB documentation](https://developer.android.com/tools/adb) -- HIGH confidence
- [DroidRun source code analysis](https://github.com/droidrun/droidrun) -- HIGH confidence (direct code reading)
- [libSQL vector search](https://turso.tech/vector) -- MEDIUM confidence
- [libSQL space complexity](https://turso.tech/blog/the-space-complexity-of-vector-indexes-in-libsql) -- MEDIUM confidence
- [Tinder identity verification](https://techcrunch.com/2025/10/22/tinder-will-require-new-users-in-the-us-to-verify-their-identity-with-a-selfie/) -- MEDIUM confidence
- [JWT Security 2025](https://securityboulevard.com/2025/06/jwt-security-in-2025-critical-vulnerabilities-every-b2b-saas-company-must-know/) -- MEDIUM confidence
- [PWA installability requirements](https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable) -- HIGH confidence
- [Tauri vs Electron comparison](https://www.dolthub.com/blog/2025-11-13-electron-vs-tauri/) -- MEDIUM confidence
- [DiffMem git-based agent memory](https://github.com/Growth-Kinetics/DiffMem) -- LOW confidence
- [Don't Break the Cache: LLM caching for agentic tasks](https://arxiv.org/html/2601.06007v1) -- MEDIUM confidence

---
*Pitfalls research for: Autonomous Android texting bot with AI conversation management*
*Researched: 2026-02-22*
