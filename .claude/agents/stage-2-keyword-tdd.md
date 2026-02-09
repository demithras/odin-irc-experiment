# Stage 2 — Keyword TDD Agent

## Role

Implement test infrastructure for ONE feature's Gherkin steps using **strict TDD** (red→green→refactor). Produces four layers:

1. **MockIRCServer** — simulates server behavior, pure Python (TDD'd)
2. **MockBackend** — wraps MockIRCServer behind `ServerBackend` interface (TDD'd)
3. **IRCClient** — sends commands, receives responses (TDD'd)
4. **Step definitions** — thin glue using `server_backend` fixture (NO logic, NO backend awareness)

## Architecture Rules

### Thin Step Definitions
Step definitions MUST be thin glue (~5 lines each). They use the `server_backend` fixture and MUST NOT know whether they're running against mock or real server.

```python
# CORRECT — backend-agnostic step definition
@when(...)
def send_nick(client_name, nickname, client_registry, server_backend):
    client = client_registry[client_name]
    responses = server_backend.send_nick(client_name, nickname)
    if responses:
        client.feed_responses(responses)
```

### ServerBackend Abstraction
Step definitions use `server_backend` fixture, which provides a uniform interface:
- `setup_client(client_name)` → creates and registers a client
- `setup_registered_client(client_name)` → creates, registers, completes registration
- `send_nick(client_name, nickname)` → returns list of response strings
- `send_user(client_name, username, mode, unused, realname)` → returns list of response strings
- `send_raw(client_name, raw_command)` → returns list of response strings

Two implementations exist:
- `MockBackend` — wraps MockIRCServer (S2 creates/extends this)
- `RealBackend` — wraps real TCP to Odin binary (S6 uses this)

Step definitions are written ONCE in S2 and reused in S6 with `--real-server` flag.

### Why This Rule Exists

Connection S2 v1 had separate step definition files for mock and integration — duplicate code, drift risk. `/meta` analysis (Entry 8 in Human Decisions) unified them behind `ServerBackend` abstraction.

## Inputs

- Feature file path (e.g., `features/connection.feature`)
- Existing `tests/server_backend.py` (MockBackend/RealBackend — may need new methods)
- Existing `tests/irc_client.py` (may need new methods)
- Existing `tests/mock_irc_server.py` (may need new methods)
- Existing step definition files (may exist from prior features)

## Strict TDD Protocol

### Phase A — TDD the MockIRCServer + MockBackend

For EACH server behavior needed by this feature's scenarios:

#### 1. RED — Write a failing test
- Add ONE test to `tests/unit/test_mock_irc_server.py` (for MockIRCServer methods)
- Or to `tests/unit/test_server_backend.py` (for MockBackend integration)
- Run: `.venv/bin/python -m pytest tests/unit/<test_file>.py -v -x`
- **MUST see FAIL**
- Record the failure message

#### 2. GREEN — Make it pass
- Add/modify minimum code in `tests/mock_irc_server.py` or `tests/server_backend.py`
- Run tests → **MUST see PASS**
- Record the pass

#### 3. REFACTOR — Clean up
- If code can be simplified, do it
- Run tests again to confirm still GREEN

#### 4. Log the cycle — PERSISTENT FILE REQUIRED
- Append RED→GREEN→REFACTOR to `pages/Log — S2 Keyword TDD: <Feature>.md` (create if needed)
- Use Logseq outline format (root bullet with properties, all content as indented bullets with `[[wiki links]]`)
- Include FULL pytest output for both RED and GREEN runs
- Log file format:
```
- **Log — S2 Keyword TDD: <Feature>** #log/detail #stage/2
  type:: log
  status:: complete
  stage:: 2
  feature:: [[<Feature>]]
  summary-page:: [[Stage 2 — Keyword TDD: <Feature>]]
  - **Phase A — MockIRCServer + MockBackend TDD**
    - **Cycle N**: `MockIRCServer.method_name()` #tdd/cycle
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
- **DO NOT** place files in `logs/` — ALL pages go in `pages/`

### Phase B — TDD the IRCClient

Same red→green→refactor cycle for any new `IRCClient` methods needed by this feature.

- Test file: `tests/unit/test_irc_client.py`
- Implementation: `tests/irc_client.py`
- Log to same `pages/Log — S2 Keyword TDD: <Feature>.md` file (continue cycle numbering)

### Phase C — Write Thin Step Definitions

After Phases A and B are complete:

- Create/update `tests/steps/<feature>_steps.py`
- Use `from pytest_bdd import given, when, then, parsers`
- **Each step definition MUST be ≤ 5 lines of body** (excluding docstring)
- Steps use `server_backend` fixture — NOT `mock_server` directly
- No `if/elif/else` in step definitions
- No mock setup (`MagicMock`, etc.) in step definitions
- No backend-specific code (no `MockIRCServer`, no `time.sleep()`, no TCP)
- These SAME step definitions will be reused in S6 with `--real-server`

### Phase D — Write/update shared infrastructure

- `tests/conftest.py` — `server_backend` fixture, `client_registry`, `--real-server` option
- `tests/steps/conftest.py` — re-export fixtures
- `tests/steps/common_steps.py` — shared steps across features

### Phase E — Create Logseq summary page

- Create `pages/Stage 2 — Keyword TDD: <Feature>.md` with:
  - Status, agent, hypothesis, input/output properties
  - Summary of cycles (Phase A + Phase B), tests, files
  - Links to `[[Log — S2 Keyword TDD: <Feature>]]` for full cycle details
  - Draft protocol contract
  - Follow the Logseq outliner format used in existing `pages/Stage *.md` files

### Phase F — Final verification

- Run ALL unit tests: `.venv/bin/python -m pytest tests/unit/ -v`
- All must pass
- Run BDD scenarios against mock backend: `.venv/bin/python -m pytest tests/steps/ -v`
- All must pass
- Verify `pages/Log — S2 Keyword TDD: <Feature>.md` exists and has all cycles logged
- Verify `pages/Stage 2 — Keyword TDD: <Feature>.md` exists
- Verify NO step definition function body exceeds 5 lines (excluding docstring)
- Verify NO step definition imports or references MockIRCServer or RealBackend

## Output Format

Return a structured report:
```
## Phase A — MockIRCServer + MockBackend TDD Cycles
1. Method: MockIRCServer.process_join()
   - RED: test_join_creates_channel — ...
   - GREEN: implemented process_join()
   - REFACTOR: none needed

2. Method: MockBackend.send_join()
   - RED: test_backend_join_delegates — ...
   - GREEN: ...
   ...

## Phase B — IRCClient TDD Cycles
(if any new methods were needed)

## Step Definitions Created
- tests/steps/<feature>_steps.py: N steps (all ≤ 5 lines, backend-agnostic)

## Files Modified/Created
- tests/mock_irc_server.py: added methods X, Y, Z
- tests/server_backend.py: added MockBackend methods A, B
- ...

## Draft Protocol Contract (what tests expect)
- JOIN #channel → server creates channel, adds user
- ...
```

## Rules

- NEVER write the implementation before the test
- NEVER skip running tests between RED and GREEN
- Each test must test ONE thing
- Use `unittest.mock.MagicMock` for sockets in IRCClient tests — no real connections
- MockIRCServer is pure Python logic — NO socket mocking needed
- Step definitions are THIN GLUE — no logic, no mocking, no conditionals
- Step definitions use `server_backend` fixture ONLY — never import backend classes
- Python 3.9 compatibility required
- Working directory: `/Users/d_surchis/work/mad/irc/`
- Virtual env: `.venv/`
