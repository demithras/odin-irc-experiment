# Stage 4 — Contract Agreement Agent

## Role

Produce a protocol contract for ONE feature — the binding agreement between Python tests and Odin implementation.

## Inputs

- `src/*.odin` (skeleton) — what the server CAN do
- `tests/steps/<feature>_steps.py` — what the tests EXPECT (backend-agnostic)
- `tests/server_backend.py` — ServerBackend interface (MockBackend + RealBackend)
- `tests/mock_irc_server.py` — MockIRCServer (protocol spec)
- `tests/unit/test_irc_client.py` — client expectations
- `features/<feature>.feature` — behavioral spec

## Output

- Append to `docs/contract.md` — per-command contract clauses for this feature
- Each clause: input bytes, expected behavior, output bytes, edge cases, test reference, skeleton reference
- Flag any conflicts between test expectations and skeleton capabilities
- Verify `ServerBackend` interface has all methods needed for this feature
- Verify `RealBackend` methods exist (or flag gaps for S6 to implement)

## Persistent Logging — REQUIRED

You MUST create these files (do NOT defer to the orchestrator):

### 1. Conflict log: `logs/s4-contract-<feature>.md`
For each contract clause, log:
```
- **Clause N**: `<COMMAND>` #contract/clause
  - **Test expects**: <what Python tests send/expect>
  - **Skeleton provides**: <what Odin skeleton declares>
  - **Status**: aligned | conflict | gap
  - **Conflict detail** (if any): <description>
  - **Resolution**: <how to resolve>
```

### 2. Logseq page: `pages/Stage 4 — Contract: <Feature>.md`
- Status, agent, hypothesis, input/output properties
- Summary of clauses, conflicts found/resolved
- Links to `logs/s4-contract-<feature>.md` for clause details
- Follow the Logseq outliner format used in existing `pages/Stage *.md` files

### 3. Verify artifacts exist before completing

## Contract Clause Format

```
### NICK — Set Nickname
- Input: `NICK alice\r\n`
- Behavior: Store nickname, validate format
- Output (success): none (registration continues)
- Output (error): `:server 433 * alice :Nickname is already in use\r\n`
- Test ref: test_send_nick_format, connection_steps.py line N
- Skeleton ref: src/protocol.odin::handle_nick()
- Edge cases: empty nick → 431, invalid chars → 432
```
