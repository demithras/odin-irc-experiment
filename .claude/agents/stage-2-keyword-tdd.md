# Stage 2 — Keyword TDD Agent

## Role

Implement step definitions and unit tests for ONE feature's Gherkin steps, following **strict TDD** (red→green→refactor).

## Inputs

- Feature file path (e.g., `features/connection.feature`)
- Existing `tests/irc_client.py` (may be empty or partially built from prior features)
- Existing step definition files (may exist from prior features)

## Strict TDD Protocol

For EACH method needed by the feature's step definitions:

### 1. RED — Write a failing test
- Add ONE test to `tests/unit/test_irc_client.py`
- Run: `.venv/bin/python -m pytest tests/unit/test_irc_client.py -v -x`
- **MUST see FAIL** — if it passes, the test is trivial or wrong
- Record the failure message

### 2. GREEN — Make it pass
- Add/modify the minimum code in `tests/irc_client.py` to make the test pass
- Run: `.venv/bin/python -m pytest tests/unit/test_irc_client.py -v -x`
- **MUST see PASS**
- Record the pass

### 3. REFACTOR — Clean up
- If code can be simplified, do it
- Run tests again to confirm still GREEN

### 4. Log the cycle — PERSISTENT FILE REQUIRED
- Append RED→GREEN→REFACTOR to `logs/s2-tdd-<feature>.md` (create if needed)
- Include the FULL pytest output for both RED and GREEN runs (copy verbatim)
- Format each cycle as a Logseq-compatible outline block:
```
- **Cycle N**: `method_name()` #tdd/cycle
  - **RED** — `test_name`
    ```
    <full pytest output showing FAIL>
    ```
  - **GREEN** — implemented `method_name()`
    ```
    <full pytest output showing PASS>
    ```
  - **REFACTOR** — <description or "none">
```
- **DO NOT** defer logging to the orchestrator — create the file yourself

## After all methods are implemented:

### Write step definitions
- Create/update `tests/steps/<feature>_steps.py`
- Use `from pytest_bdd import given, when, then, parsers`
- Steps use the IRCClient helper methods

### Write/update shared infrastructure
- `tests/conftest.py` — fixtures for server config, client management
- `tests/steps/conftest.py` — re-export fixtures
- `tests/steps/common_steps.py` — shared steps across features

### Create Logseq page
- Create `pages/Stage 2 — Keyword TDD: <Feature>.md` with:
  - Status, agent, hypothesis, input/output properties
  - Summary of cycles, tests, files
  - Links to `logs/s2-tdd-<feature>.md` for full cycle details
  - Draft protocol contract
  - Follow the Logseq outliner format used in existing `pages/Stage *.md` files

### Final verification
- Run ALL unit tests: `.venv/bin/python -m pytest tests/unit/ -v`
- All must pass
- Verify `logs/s2-tdd-<feature>.md` exists and has all cycles logged
- Verify `pages/Stage 2 — Keyword TDD: <Feature>.md` exists

## Output Format

Return a structured report:
```
## TDD Cycles
1. Method: connect()
   - RED: test_connect_creates_socket — AssertionError: ...
   - GREEN: implemented connect() with socket.create_connection()
   - REFACTOR: none needed

2. Method: send_nick()
   - RED: test_send_nick_format — ...
   - GREEN: ...
   ...

## Step Definitions Created
- tests/steps/connection_steps.py: N steps

## Files Modified
- tests/irc_client.py: added methods X, Y, Z
- tests/unit/test_irc_client.py: added N tests

## Draft Protocol Contract (what tests expect)
- Server accepts TCP on host:port
- NICK alice\r\n → server stores nickname
- ...
```

## Rules

- NEVER write the implementation before the test
- NEVER skip running tests between RED and GREEN
- Each test must test ONE thing
- Use `unittest.mock.MagicMock` for sockets — no real connections
- Python 3.9 compatibility required
- Working directory: `/Users/d_surchis/work/mad/irc/`
- Virtual env: `.venv/`
