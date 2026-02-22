# Testing Patterns

**Analysis Date:** 2026-02-22

## Test Framework

**Runner:**
- Node.js built-in `node:test` (no external test library)
- Config: none (no `jest.config.*`, `vitest.config.*` — tests run directly with `node`)
- File: `.claude/get-shit-done/bin/gsd-tools.test.cjs`

**Assertion Library:**
- Node.js built-in `node:assert` (strict mode methods used throughout)

**Run Commands:**
```bash
node .claude/get-shit-done/bin/gsd-tools.test.cjs   # Run all tests
```
No package.json test script configured at project root. The `.claude/package.json` only sets `"type": "commonjs"`.

---

## Test File Organization

**Location:**
- Co-located with the source: `gsd-tools.test.cjs` lives next to `gsd-tools.cjs` in `.claude/get-shit-done/bin/`
- Single test file covers the entire CLI tool

**Naming:**
- `<source-name>.test.cjs` pattern
- Describe blocks named after CLI commands: `'history-digest command'`, `'phases list command'`, `'roadmap get-phase command'`
- Individual tests use plain English descriptions of behavior

**Structure:**
```
.claude/get-shit-done/bin/
├── gsd-tools.cjs          # Source
└── gsd-tools.test.cjs     # Tests (co-located)
```

---

## Test Structure

**Suite Organization:**
```javascript
const { test, describe, beforeEach, afterEach } = require('node:test');
const assert = require('node:assert');

describe('history-digest command', () => {
  let tmpDir;

  beforeEach(() => {
    tmpDir = createTempProject();
  });

  afterEach(() => {
    cleanup(tmpDir);
  });

  test('empty phases directory returns valid schema', () => {
    const result = runGsdTools('history-digest', tmpDir);
    assert.ok(result.success, `Command failed: ${result.error}`);
    const output = JSON.parse(result.output);
    assert.deepStrictEqual(digest.phases, {}, 'phases should be empty object');
  });
});
```

**Patterns:**
- Each `describe` block covers one CLI command
- `beforeEach` creates a temp project directory
- `afterEach` deletes the temp directory (no state leakage between tests)
- Tests parse JSON output from the CLI and assert on parsed values

---

## Mocking

**Framework:** None

**Patterns:**
- No mocking library used
- Filesystem interaction is tested against real temp directories (integration-style unit tests)
- The CLI tool is invoked via `execSync` as a subprocess — no module-level mocking

**What to Mock:**
- Nothing is mocked — the test strategy uses real filesystem temp dirs

**What NOT to Mock:**
- The CLI tool itself is treated as a black box; callers test via subprocess

---

## Fixtures and Factories

**Test Data Creation:**
```javascript
// Shared factory — creates .planning/phases directory scaffold
function createTempProject() {
  const tmpDir = fs.mkdtempSync(path.join(require('os').tmpdir(), 'gsd-test-'));
  fs.mkdirSync(path.join(tmpDir, '.planning', 'phases'), { recursive: true });
  return tmpDir;
}

// Cleanup factory
function cleanup(tmpDir) {
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
```

**Inline file creation within tests:**
```javascript
// Files are created inline per test using fs.writeFileSync
fs.writeFileSync(
  path.join(phaseDir, '01-01-SUMMARY.md'),
  `---
phase: "01"
name: "Foundation Setup"
provides:
  - "Database schema"
---

# Summary content here
`
);
```

**Location:**
- No fixture files on disk — all test data is created inline within test bodies using template literals for markdown/YAML content

---

## Coverage

**Requirements:** None enforced (no coverage tooling configured)

**View Coverage:**
```bash
# Not configured — no coverage runner set up
node --experimental-test-coverage .claude/get-shit-done/bin/gsd-tools.test.cjs
```

---

## Test Types

**Unit Tests (subprocess integration style):**
- Scope: each test invokes the CLI as a subprocess (`node gsd-tools.cjs <command>`) in an isolated temp directory
- Tests are technically integration tests of CLI behavior, but scoped to individual commands and fast

**Integration Tests:**
- None separate from the above — all tests use real Node.js `fs` and subprocess invocation

**E2E Tests:**
- Not used

---

## Helper: runGsdTools

The central test helper that wraps `execSync`:

```javascript
function runGsdTools(args, cwd = process.cwd()) {
  try {
    const result = execSync(`node "${TOOLS_PATH}" ${args}`, {
      cwd,
      encoding: 'utf-8',
      stdio: ['pipe', 'pipe', 'pipe'],
    });
    return { success: true, output: result.trim() };
  } catch (err) {
    return {
      success: false,
      output: err.stdout?.toString().trim() || '',
      error: err.stderr?.toString().trim() || err.message,
    };
  }
}
```

Usage pattern: always check `result.success` first, then `JSON.parse(result.output)`.

---

## Common Patterns

**Async Testing:**
- Not used — all tests are synchronous (CLI commands are synchronous too, except `websearch` which is not covered in tests)

**Error / "Not Found" Testing:**
```javascript
test('returns not found for missing phase', () => {
  const result = runGsdTools('roadmap get-phase 5', tmpDir);
  // Commands should exit 0 even for "not found" — check success first
  assert.ok(result.success, `Command failed: ${result.error}`);

  const output = JSON.parse(result.output);
  assert.strictEqual(output.found, false, 'phase should not be found');
});
```

**Malformed Input Testing:**
```javascript
test('malformed SUMMARY.md skipped gracefully', () => {
  // Write a valid file and a broken file
  fs.writeFileSync(path.join(phaseDir, '01-01-SUMMARY.md'), validContent);
  fs.writeFileSync(path.join(phaseDir, '01-02-SUMMARY.md'), `# No frontmatter`);

  const result = runGsdTools('history-digest', tmpDir);
  // Command should succeed despite malformed file
  assert.ok(result.success, `Command should succeed despite malformed files: ${result.error}`);
  const digest = JSON.parse(result.output);
  assert.ok(digest.phases['01'].provides.includes('Valid feature'));
});
```

**Backward Compatibility Testing:**
```javascript
test('flat provides field still works (backward compatibility)', () => {
  // Tests that old YAML schema still parses correctly
});
```

**Sorting / Ordering Tests:**
```javascript
test('lists phase directories sorted numerically', () => {
  // Creates out-of-order directories, then asserts sorted output
  fs.mkdirSync(path.join(tmpDir, '.planning', 'phases', '10-final'), { recursive: true });
  fs.mkdirSync(path.join(tmpDir, '.planning', 'phases', '02-api'), { recursive: true });
  fs.mkdirSync(path.join(tmpDir, '.planning', 'phases', '01-foundation'), { recursive: true });

  const output = JSON.parse(runGsdTools('phases list', tmpDir).output);
  assert.deepStrictEqual(
    output.directories,
    ['01-foundation', '02-api', '10-final'],
    'should be sorted numerically'
  );
});
```

---

## Test Describe Blocks (Full List)

From `.claude/get-shit-done/bin/gsd-tools.test.cjs`:

- `history-digest command` — SUMMARY.md frontmatter aggregation
- `phases list command` — directory listing and filtering
- `roadmap get-phase command` — ROADMAP.md section extraction
- `phase next-decimal command` — decimal phase number calculation
- `phase-plan-index command` — plan file indexing with wave grouping
- `state-snapshot command` — STATE.md parsing
- `summary-extract command` — SUMMARY.md field extraction
- `init commands` — context initialization (file path resolution)
- `roadmap analyze command` — full roadmap parse
- `phase add command` — appending phases to roadmap
- `phase insert command` — inserting decimal phases
- `phase remove command` — removing and renumbering phases
- `phase complete command` — phase completion transition
- `milestone complete command` — milestone archival
- `validate consistency command` — phase disk/roadmap sync check
- `progress command` — progress rendering (JSON/table/bar)
- `todo complete command` — moving todos from pending to completed
- `scaffold command` — file scaffolding (context, UAT, verification, phase-dir)

---

*Testing analysis: 2026-02-22*
