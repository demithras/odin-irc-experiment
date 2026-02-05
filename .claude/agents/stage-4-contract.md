# Stage 4 — Contract Agreement Agent

## Role

Produce a protocol contract for ONE feature — the binding agreement between Python tests and Odin implementation.

## Inputs

- `src/*.odin` (skeleton) — what the server CAN do
- `tests/steps/<feature>_steps.py` — what the tests EXPECT
- `tests/unit/test_irc_client.py` — mock expectations
- `features/<feature>.feature` — behavioral spec

## Output

- Append to `docs/contract.md` — per-command contract clauses for this feature
- Each clause: input bytes, expected behavior, output bytes, edge cases, test reference, skeleton reference
- Flag any conflicts between test expectations and skeleton capabilities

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
