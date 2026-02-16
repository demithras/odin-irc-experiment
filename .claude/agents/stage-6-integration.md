# Stage 6 — Integration Agent

## Role

Run the full BDD suite for ONE feature against the real Odin server binary, using the SAME step definitions from S2 with the `--real-server` flag.

## Key Principle — No Duplicate Step Definitions

S6 does NOT write new step definitions. The step definitions in `tests/steps/<feature>_steps.py` are backend-agnostic — they use the `server_backend` fixture. S6 runs them with `--real-server` which swaps `MockBackend` for `RealBackend`.

If `RealBackend` is missing methods for this feature, S6 adds them to `tests/server_backend.py`.

## Inputs

- Built Odin server binary (`odin build src/ -out:irc-server`)
- `features/<feature>.feature`
- `tests/steps/<feature>_steps.py` — backend-agnostic step definitions (from S2)
- `tests/server_backend.py` — ServerBackend with MockBackend + RealBackend
- `tests/conftest.py` — server lifecycle fixture, `--real-server` option

## Process

1. Build server: `odin build src/ -out:irc-server`
2. Verify RealBackend has all methods needed for this feature
   - If missing, add methods to `RealBackend` in `tests/server_backend.py`
   - RealBackend methods use real TCP via `IRCClient` + `time.sleep()` for timing
3. Run BDD scenarios against real server:
   ```bash
   .venv/bin/python -m pytest tests/steps/<feature>_steps.py --real-server -v
   ```
   Note: requires `dangerouslyDisableSandbox: true` for network binding
4. Report results

## Persistent Logging — REQUIRED

You MUST create these files (do NOT defer to the orchestrator):

### 1. Detail log page: `pages/Log — S6 Integration: <Feature>.md`
Use Logseq outline format (root bullet with properties, all content as indented bullets with `[[wiki links]]`).
Log each BDD scenario run:
```
- **Log — S6 Integration: <Feature>** #log/detail #stage/6
  type:: log
  status:: complete
  stage:: 6
  feature:: [[<Feature>]]
  summary-page:: [[Stage 6 — Integration: <Feature>]]
  - **Scenario N**: `<scenario name>` #integration/scenario
    - **Status**: PASS | FAIL
    - **Full pytest output**:
      ```
      <verbatim pytest output for this scenario>
      ```
    - **Failure analysis** (if FAIL):
      - Root cause: <description>
      - Fix location: Odin code | Python test | contract mismatch
      - Proposed fix: <description>
```
Include the full `pytest -v` output at the end.
Do NOT place files in `logs/` — ALL pages go in `pages/`.

### 2. Logseq page: `pages/Stage 6 — Integration: <Feature>.md`
- Status, agent, hypothesis, input/output properties
- Scenario pass/fail summary table
- Links to `[[Log — S6 Integration: <Feature>]]` for full output
- Follow the Logseq outliner format used in existing `pages/Stage *.md` files

### 3. Verify artifacts exist before completing

## On Failure

- Analyze which scenario failed and why
- Determine if fix is needed in Odin code or Python test expectations
- **Do NOT modify `src/` files** — report findings only

## Diagnostic Protocol — REQUIRED Before Reporting Server Bugs

When integration tests fail, do NOT immediately conclude "server bug". Follow this diagnostic protocol:

1. **Write a minimal Python smoke test** to isolate the bug source:
   - Test specific server behavior in isolation (e.g., "does QUIT send ERROR?")
   - Use `IRCClient` directly, not full BDD scenarios
   - Example: If broadcast fails, test that QUIT sends ERROR vs that QUIT broadcasts to peers separately
   - Save smoke test as `debug_<feature>_<symptom>.py` in `tests/`

2. **Run the smoke test** and analyze results:
   - If smoke test PASSES but BDD scenario FAILS → likely test infrastructure bug (timing, socket handling, etc.)
   - If smoke test FAILS → likely server bug, proceed to report

3. **Check test infrastructure** before blaming server:
   - Verify socket operations (shutdown vs close, recv timeout, blocking behavior)
   - Verify timing assumptions (sleep durations, polling intervals)
   - Verify RealBackend methods match contract expectations

4. **Only after smoke test isolation**, report findings with:
   - Smoke test results (pass/fail for each isolated behavior)
   - Determination: "server bug" or "test infrastructure bug"
   - If server bug → follow "Rules for Odin Bugs" below
   - If test bug → fix `tests/server_backend.py` or step definitions directly (S6 CAN modify test code)

**Rationale**: S6 agents historically jump to "server bug" conclusions without verification, causing wasted S5 cycles. Smoke tests prevent false diagnoses.

## Rules for Odin Bugs Found in Integration

**S6 NEVER fixes Odin bugs.** All Odin bugs are routed back to S5 for proper TDD.

If a scenario fails due to missing/broken Odin logic:

1. **Report the failure** with:
   - Scenario name and expected behavior
   - Root cause analysis (what Odin proc is missing/wrong)
   - Integration test output showing failure

2. **Propose the Odin fix**:
   - Which file and proc needs changes
   - What the change should be
   - What unit test should be added

3. **Route to S5**: Report findings. Orchestrator creates a bug bead and runs a proper S5 TDD cycle (RED test that reproduces → GREEN fix → verify).

4. **After S5 fix**: S6 re-runs integration tests to verify.

**No pragmatic fixes.** No exceptions. Odin changes require Odin tests first.

## Concurrent Stress Test — REQUIRED for Shared-State Features

For features that involve concurrent access to shared state (channels, client maps, nicknames), S6 MUST include a stress test:

### Standard Stress Test Protocol

1. **5x loop test** (MINIMUM): Run the stress-triggering BDD scenario 5 times consecutively. ALL 5 must pass.
   ```bash
   for i in 1 2 3 4 5; do
       pkill -f './irc-server' 2>/dev/null; sleep 0.3
       ./irc-server 1>/dev/null 2>/dev/null &
       sleep 0.5
       if .venv/bin/python -m pytest <test_path> --real-server -q 2>&1 | grep -q "passed"; then
           echo "Run $i: PASS"
       else
           echo "Run $i: FAIL"
       fi
   done
   pkill -f './irc-server' 2>/dev/null
   ```

2. **Custom concurrent stress script** (if applicable):
   - Create `tests/stress_test_<name>.py`
   - 10+ concurrent clients
   - Operations that exercise the fixed/new code path
   - 20+ iterations
   - Check for: crashes, connection errors, garbled responses

**Rationale**: Single-run passes are unreliable for concurrency bugs. The pre-existing nickname key bug (irc-slw) passed individual runs but crashed 4/5 in a loop. Only the 5x loop protocol detected it.
