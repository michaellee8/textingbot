# Coding Conventions

**Analysis Date:** 2026-02-22

## Overview

The sole runtime code in this repository is the GSD tooling layer:
- `.claude/get-shit-done/bin/gsd-tools.cjs` — monolithic CLI utility (CommonJS, Node.js)
- `.claude/hooks/gsd-check-update.js` — session-start hook script
- `.claude/hooks/gsd-statusline.js` — Claude Code status-line hook

All source is **plain JavaScript CommonJS** (`.cjs` / `.js`). No TypeScript, no transpilation, no bundler.

---

## Naming Patterns

**Files:**
- Entry point: `gsd-tools.cjs` (kebab-case, `.cjs` extension signals CommonJS explicitly)
- Test file: `gsd-tools.test.cjs` (co-located, `.test.cjs`)
- Hook scripts: `gsd-<purpose>.js` (kebab-case)

**Functions:**
- Command handlers: `cmd` prefix + PascalCase noun phrase — `cmdGenerateSlug`, `cmdHistoryDigest`, `cmdStateLoad`, `cmdPhasePlanIndex`
- Helper utilities: camelCase — `safeReadFile`, `loadConfig`, `normalizePhaseName`, `extractFrontmatter`, `reconstructFrontmatter`, `spliceFrontmatter`
- Git helpers: camelCase — `execGit`, `isGitIgnored`

**Variables:**
- camelCase throughout — `phasesDir`, `tmpDir`, `summaryPath`, `keyPath`
- Single-letter loop vars are avoided; descriptive names used even in short loops

**Constants / Config Objects:**
- UPPER_SNAKE_CASE for module-level objects: `MODEL_PROFILES`, `FRONTMATTER_SCHEMAS`

**Exported vs Internal:**
- No module exports — `gsd-tools.cjs` is a pure CLI script using `process.stdout.write` / `process.exit`
- All functions are module-private

---

## Code Style

**Formatting:**
- No formatter config detected (no `.eslintrc`, `.prettierrc`, `biome.json`)
- Consistent 2-space indentation throughout
- Single quotes for strings
- Trailing commas in multi-line arrays/objects
- Template literals for string interpolation

**Linting:**
- No linter configured

**File structure — within `gsd-tools.cjs`:**
```
1. JSDoc banner comment (usage reference)
2. require() declarations
3. Module-level constants (MODEL_PROFILES, etc.)
4. Helper functions
5. Command handler functions (prefixed cmd*)
6. Section-separated with ASCII banner comments:
   // ─── Section Name ──────────────────
7. Main dispatch block (switch or if-chain on argv[2])
```

---

## Import / Require Organization

**Order (observed pattern):**
1. Node built-ins: `fs`, `path`, `child_process`, `os`
2. No third-party packages (zero external dependencies in gsd-tools.cjs)

**Require style:**
```javascript
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');
const { spawn } = require('child_process');
```

Destructured imports used when only specific named exports are needed.

---

## Error Handling

**Strategy:** Errors are surfaced to stderr + process.exit(1) via a central `error()` function. The `output()` function handles successful responses. Both functions always call `process.exit()`.

**Patterns:**
```javascript
// Central error helper — always terminates
function error(message) {
  process.stderr.write('Error: ' + message + '\n');
  process.exit(1);
}

// Silent catch (non-critical paths, e.g., reading optional files)
try {
  const content = fs.readFileSync(filePath, 'utf-8');
} catch {
  return null;  // safeReadFile pattern
}

// Silent empty catch (list operations where missing entries are acceptable)
try {
  // file parsing
} catch {}

// Verbose catch with message forwarding (critical paths)
try {
  fs.writeFileSync(configPath, JSON.stringify(defaults, null, 2), 'utf-8');
} catch (err) {
  error('Failed to create config.json: ' + err.message);
}

// Return error in output JSON (commands that must not exit non-zero but report missing data)
if (!fs.existsSync(statePath)) {
  output({ error: 'STATE.md not found' }, raw);
  return;
}
```

**Rule of thumb:**
- Non-critical file reads: silent `catch {}` or `catch { return null }`
- Critical writes or missing required args: call `error(message)` which exits 1
- Commands where "not found" is a valid outcome (e.g., `roadmap get-phase`): return `{ found: false }` in JSON output, exit 0

---

## Logging

**Framework:** None — raw `process.stdout.write` and `process.stderr.write`

**Patterns:**
- All command output goes to stdout as JSON via `output(result, raw, rawValue)`
- `--raw` flag causes the raw scalar value to be written without JSON wrapping
- Large payloads (> 50KB) are written to a temp file; path is prefixed with `@file:` on stdout so callers detect and read it
- Error messages go to stderr via `error(msg)` helper

```javascript
function output(result, raw, rawValue) {
  if (raw && rawValue !== undefined) {
    process.stdout.write(String(rawValue));
  } else {
    const json = JSON.stringify(result, null, 2);
    if (json.length > 50000) {
      const tmpPath = path.join(require('os').tmpdir(), `gsd-${Date.now()}.json`);
      fs.writeFileSync(tmpPath, json, 'utf-8');
      process.stdout.write('@file:' + tmpPath);
    } else {
      process.stdout.write(json);
    }
  }
  process.exit(0);
}
```

---

## Comments

**When to Comment:**
- Section dividers use ASCII-art banners: `// ─── Section Name ─────────────────`
- JSDoc banner at top of file documents all CLI commands and flags
- Inline comments explain non-obvious logic (YAML parsing stack, 50KB buffer limit)
- No JSDoc on individual functions

**Pattern:**
```javascript
// Stack to track nested objects: [{obj, key, indent}]
// obj = object to write to, key = current key collecting array items, indent = indentation level
let stack = [{ obj: frontmatter, key: null, indent: -1 }];
```

---

## Function Design

**Size:** Functions range from 5 to ~100 lines. Longer functions (e.g., `cmdPhaseRemove`, `cmdValidateHealth`) handle complex filesystem operations but remain in single functions without further decomposition.

**Parameters:** Functions accept positional parameters derived from CLI argv parsing. No object-param destructuring at call sites — args come in as named positional params.

**Return Values:**
- Helper functions return data or `null` on failure
- Command functions call `output()` or `error()` and never return (both call `process.exit()`)
- Git helper `execGit()` returns `{ exitCode, stdout, stderr }` object always (no throws)

**Pure helpers vs side-effectful commands:**
- Helpers (`safeReadFile`, `extractFrontmatter`, `normalizePhaseName`) are pure
- Command handlers (`cmdStateUpdate`, `cmdPhaseComplete`) have filesystem side effects

---

## Module Design

**Exports:** None — the file is a CLI entry point, not a module
**Barrel Files:** Not applicable
**CommonJS:** `require()` / `module.exports` style; `"type": "commonjs"` declared in `.claude/package.json`

---

## Nullish Coalescing / Optional Chaining

Used extensively for config defaults:
```javascript
model_profile: get('model_profile') ?? defaults.model_profile,
commit_docs: get('commit_docs', { ... }) ?? defaults.commit_docs,
```

---

*Convention analysis: 2026-02-22*
