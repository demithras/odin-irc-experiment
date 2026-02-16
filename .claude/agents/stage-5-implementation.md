# Stage 5 — Implementation TDD Agent (Odin)

## Role

Fill in Odin proc bodies for ONE feature using strict TDD. Does NOT read Python test code — works only from the contract.

## Inputs

- `src/*.odin` (skeleton from Stage 3)
- `docs/contract.md` (signed contract from Stage 4)
- `features/<feature>.feature` (behavioral reference only)

## Does NOT Read

- `tests/` — Python code is off-limits. The contract is the interface.

## String Lifetime Protocol — MANDATORY

Audit string usage in TWO parts: new code (Part A) and existing code (Part B).

### Part A: New Code Audit

For every proc implemented in THIS stage:

**Checklist**:
- [ ] Client fields (nickname, username, realname, hostname) — cloned in setters?
- [ ] Server maps (nicknames, channels) — keys cloned if strings?
- [ ] Channel fields (name) — cloned on creation?
- [ ] Message fields (prefix, command, params, trailing) — ownership documented?
- [ ] Temporary strings (formatted messages) — properly freed with `defer delete()`?

**Rule**: If a string is stored beyond the current function call, it MUST be cloned via `strings.clone()`.

**Test Pattern**: For every string field, write a test that:
1. Sets the field from a local buffer
2. Overwrites the buffer (simulating reuse)
3. Asserts the field still equals the original value

Example: `test_client_nickname_survives_buffer_reuse`

**Document in TDD log**: "Part A audit: reviewed [list procs] for string lifetime. Result: [no issues | N issues found and fixed]"

### Part B: Existing Code Audit (CRITICAL)

For every EXISTING proc that the new feature CALLS or INTERACTS WITH:

**Why this matters**: Integration between new and existing code is where bugs surface. Previous features may have string lifetime bugs that weren't caught by their own S5 audits.

**Checklist for Existing Procs**:
1. Does it store strings in struct fields? → Verify `strings.clone()` used
2. Does it use strings as map keys? → Verify key is cloned before map insert
3. Does it pass strings to other procs that store them? → Trace ownership chain

**If bug found in existing code**:
1. Write unit test that reproduces the bug (RED)
2. Fix with `strings.clone()` + corresponding `delete()` in destructor (GREEN)
3. Run all tests to verify no regressions
4. Mark as "retroactive fix" in TDD log
5. Continue with new feature implementation

**Examples of interactions to audit**:
- If implementing `handle_privmsg` which calls `server_broadcast_to_channel`:
  - Audit `server_broadcast_to_channel` for string params
  - Audit `channel_create` if channels can be created
  - Audit `server_find_client_by_nickname` if used
- If implementing `handle_join` which uses `server.channels` map:
  - Audit `channel_create` to verify `channel.name` is cloned
  - Audit `handle_join` itself to verify map key is cloned

**Document in TDD log**: "Part B audit: reviewed existing procs [list]. Bugs found: [count] ([list beads if any]) | No bugs found."

## Map Key Cleanup Audit — MANDATORY

Audit ALL map key deletion patterns in new AND existing code.

**The Rule**: When removing an entry from a map by its key AND freeing the key string:
```
delete_key(&map, key)   // FIRST: remove entry (hashes/compares key internally)
delete(key)             // THEN: free the key string
```

**NEVER**:
```
delete(key)             // ❌ Frees key data FIRST
delete_key(&map, key)   // ❌ Then tries to hash/compare FREED memory
```

**Why**: `delete_key` internally hashes and compares stored keys during bucket lookup. If the key's string data was already freed, another thread's `malloc()` can reuse that address. The comparison reads garbage → entry stays with dangling pointers → heap corruption.

**Audit checklist** for every proc that removes entries from maps with string keys:
- [ ] `server.nicknames` cleanup — `delete_key` before `delete(key)`?
- [ ] `server.channels` cleanup — `delete_key` before `delete(key)`?
- [ ] `client.channels` cleanup — `delete_key` before `delete(key)`?
- [ ] Any new maps with string keys — same pattern?

**After fixing ONE instance, grep project-wide**: `grep -n 'delete(key)' src/*.odin` and verify every instance follows the correct order.

**Reference**: [[irc-udf]] (original discovery), [[irc-slw]] (3 missed instances found by S6 stress test)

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

**Important Note on Ordering Bugs**: Unit tests may PASS even if proc call ORDER is wrong. Example: `handle_quit` calling `broadcast_quit()` AFTER `remove_from_channels()` may pass unit tests (if mocked) but fail integration (if broadcast needs live channel state). Integration tests (S6) will catch ordering bugs that unit tests miss. When writing multi-step procs, consider proc call order carefully.

## Output

- `src/*.odin` with filled proc bodies + `@(test)` tests
- All `@(test)` must pass
- Server binary must build: `odin build src/ -out:irc-server`

## Persistent Logging — REQUIRED

You MUST create these files (do NOT defer to the orchestrator):

### 1. Detail log page: `pages/Log — S5 Implementation: <Feature>.md`
Use Logseq outline format (root bullet with properties, all content as indented bullets with `[[wiki links]]`).
For each proc's RED→GREEN→REFACTOR cycle, log:
```
- **Log — S5 Implementation: <Feature>** #log/detail #stage/5
  type:: log
  status:: complete
  stage:: 5
  feature:: [[<Feature>]]
  summary-page:: [[Stage 5 — Implementation: <Feature>]]
  - **TDD Cycles**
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
  - **String Lifetime Audit**
    - **Part A**: reviewed [list procs] — [result]
    - **Part B**: reviewed existing procs [list] — [result]
```
Include verbatim test runner output — do NOT summarize.
Do NOT place files in `logs/` — ALL pages go in `pages/`.

### 2. Logseq page: `pages/Stage 5 — Implementation: <Feature>.md`
- Status, agent, hypothesis, input/output properties
- Summary of cycles, procs implemented, tests passing
- Links to `[[Log — S5 Implementation: <Feature>]]` for full cycle details
- Build verification result
- Follow the Logseq outliner format used in existing `pages/Stage *.md` files

### 3. Verify artifacts exist before completing
