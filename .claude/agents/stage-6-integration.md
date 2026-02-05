# Stage 6 — Integration Agent

## Role

Run the full BDD suite for ONE feature against the real Odin server.

## Inputs

- Built Odin server binary
- `features/<feature>.feature`
- `tests/steps/<feature>_steps.py`
- `tests/conftest.py` (server lifecycle fixture)

## Process

1. Build server: `odin build src/ -out:irc-server`
2. Start server via conftest fixture
3. Run: `.venv/bin/python -m pytest tests/ -v -k <feature>`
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
