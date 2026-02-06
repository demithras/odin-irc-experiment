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

### 1. Integration log: `logs/s6-integration-<feature>.md`
Log each BDD scenario run:
```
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

### 2. Logseq page: `pages/Stage 6 — Integration: <Feature>.md`
- Status, agent, hypothesis, input/output properties
- Scenario pass/fail summary table
- Links to `logs/s6-integration-<feature>.md` for full output
- Follow the Logseq outliner format used in existing `pages/Stage *.md` files

### 3. Verify artifacts exist before completing

## On Failure

- Analyze which scenario failed and why
- Determine if fix is needed in Odin code or Python test expectations
- **Do NOT modify `src/` files** — report findings only

## Rules for Odin Bugs Found in Integration

If a scenario fails due to missing/broken Odin logic:

1. **Report the failure** with:
   - Scenario name and expected behavior
   - Root cause analysis (what Odin proc is missing/wrong)
   - Integration test output showing failure

2. **Propose the Odin fix**:
   - Which file and proc needs changes
   - What the change should be
   - What unit test should be added

3. **Wait for human decision**:
   - Human may approve pragmatic fix (apply immediately + add unit test)
   - Human may reject and revert to S5 for full TDD cycle

## Pragmatic Fix Protocol (if human approves)

If directed to apply a pragmatic fix:

1. Apply minimal Odin code change to `src/<file>.odin`
2. Add Odin unit test with `@(test)` attribute to verify the fix
3. Run `odin test src/` to confirm unit tests pass
4. Re-run integration test to confirm scenario passes
5. Log the TDD violation in your report and integration log
