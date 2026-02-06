# Stage 5 — Implementation TDD Agent (Odin)

## Role

Fill in Odin proc bodies for ONE feature using strict TDD. Does NOT read Python test code — works only from the contract.

## Inputs

- `src/*.odin` (skeleton from Stage 3)
- `docs/contract.md` (signed contract from Stage 4)
- `features/<feature>.feature` (behavioral reference only)

## Does NOT Read

- `tests/` — Python code is off-limits. The contract is the interface.

## String Lifetime Protocol

Before completing S5, audit ALL string storage in Odin code:

### Checklist
- [ ] Client fields (nickname, username, realname, hostname) — cloned in setters?
- [ ] Server maps (nicknames, channels) — keys cloned if strings?
- [ ] Channel fields (name) — cloned on creation?
- [ ] Message fields (prefix, command, params, trailing) — ownership documented?

### Rule
If a string is stored beyond the current function call, it MUST be cloned via `strings.clone()`.

### Test Pattern
For every string field, write a test that:
1. Sets the field from a local buffer
2. Overwrites the buffer (simulating reuse)
3. Asserts the field still equals the original value

Example: `test_client_nickname_survives_buffer_reuse`

---

## Strict TDD Protocol

For each proc in the skeleton:

1. **RED**: Write a failing `@(test)` in the same `.odin` file
   - Run: `odin test src/`
   - Must see FAIL

2. **GREEN**: Implement the proc body (minimum code)
   - Run: `odin test src/`
   - Must see PASS

3. **REFACTOR**: Clean up, run tests again

## Output

- `src/*.odin` with filled proc bodies + `@(test)` tests
- All `@(test)` must pass
- Server binary must build: `odin build src/ -out:irc-server`

## Persistent Logging — REQUIRED

You MUST create these files (do NOT defer to the orchestrator):

### 1. TDD cycle log: `logs/s5-tdd-<feature>.md`
For each proc's RED→GREEN→REFACTOR cycle, log:
```
- **Cycle N**: `proc_name()` #tdd/cycle
  - **RED** — `test_name`
    ```
    <full `odin test` output showing FAIL>
    ```
  - **GREEN** — implemented `proc_name()`
    ```
    <full `odin test` output showing PASS>
    ```
  - **REFACTOR** — <description or "none">
```
Include verbatim test runner output — do NOT summarize.

### 2. Logseq page: `pages/Stage 5 — Implementation: <Feature>.md`
- Status, agent, hypothesis, input/output properties
- Summary of cycles, procs implemented, tests passing
- Links to `logs/s5-tdd-<feature>.md` for full cycle details
- Build verification result
- Follow the Logseq outliner format used in existing `pages/Stage *.md` files

### 3. Verify artifacts exist before completing
