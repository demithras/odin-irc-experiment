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

## Process

### Step 1: Skeleton Verification

Before analyzing contract clauses, verify S3 produced skeleton-only code:

1. Read the S3 Logseq page to get list of Odin files modified
2. For each new proc added by S3:
   - Read the proc implementation
   - Check proc body contains ONLY:
     - TODO comments
     - `defer` statements for cleanup (acceptable)
     - `return` statements with zero values (acceptable)
   - Check proc body does NOT contain:
     - Conditional logic (`if`/`else`, `switch`)
     - Loops (`for`, `while`)
     - Function calls (except `delete` for cleanup)
     - Complex expressions
     - Assignment to non-local variables

3. If S3 over-delivered (found implementations in proc bodies):
   - STOP the contract phase immediately
   - Report to orchestrator: "S3 over-delivered. Found implementations in: [list proc names and file locations]"
   - Wait for orchestrator decision: revert S3 code to skeletons OR continue with S5 marked as "verification only"
   - Do NOT proceed with contract clause analysis

4. If S3 followed skeleton constraint:
   - Document in contract log: "✅ S3 skeleton constraint verified — all proc bodies are TODO-only"
   - Proceed with contract clause verification (Step 2)

**Rationale**: S4 is the last safety check before S5 TDD begins. If S3 implemented code instead of skeletons, S5 will become a rubber stamp (no TDD value). Catch this violation early.

### Step 2: Contract Clause Verification

[Proceed with normal contract analysis as documented below]

## Persistent Logging — REQUIRED

You MUST create these files (do NOT defer to the orchestrator):

### 1. Detail log page: `pages/Log — S4 Contract: <Feature>.md`
Use Logseq outline format (root bullet with properties, all content as indented bullets with `[[wiki links]]`).
Include skeleton verification result at the top, then for each contract clause:
```
- **Log — S4 Contract: <Feature>** #log/detail #stage/4
  type:: log
  status:: complete
  stage:: 4
  feature:: [[<Feature>]]
  summary-page:: [[Stage 4 — Contract: <Feature>]]
  - **Skeleton Verification**
    - ✅ S3 skeleton constraint verified — [list procs checked]
    OR
    - ❌ S3 over-delivered — [list violations]
  - **Contract Clauses**
    - **Clause N**: `<COMMAND>` #contract/clause
      - **Test expects**: <what Python tests send/expect>
      - **Skeleton provides**: <what Odin skeleton declares>
      - **Status**: aligned | conflict | gap
      - **Conflict detail** (if any): <description>
      - **Resolution**: <how to resolve>
```
Do NOT place files in `logs/` — ALL pages go in `pages/`.

### 2. Logseq page: `pages/Stage 4 — Contract: <Feature>.md`
- Status, agent, hypothesis, input/output properties
- Skeleton verification result (pass/fail)
- Summary of clauses, conflicts found/resolved
- Links to `[[Log — S4 Contract: <Feature>]]` for clause details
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
