- **Stage 4 — Contract: Connection** #stage/4 #agent/contract
  status:: completed
  agent:: sonnet (via Task delegation, agent crashed — page reconstructed by orchestrator)
  hypothesis:: [[H2 — Pipeline Trust]]
  input:: [[Stage 3 — Architecture: Connection]], [[Stage 2 — Keyword TDD]], [[connection.feature]]
  output:: `docs/contract.md`
  bead:: [[irc-7e0]]
  - **Summary**
    - 6 contract clauses analyzed — all **aligned** (0 conflicts, 0 gaps)
    - Python tests and Odin skeleton are fully compatible
    - Contract ready for [[Stage 5 — Implementation: Connection]]
  - **Clauses** → full details in [[Log — S4 Contract: Connection]]
    - **Clause 1**: NICK command — ✅ aligned
      - Tests expect: validation (empty, format, length, uniqueness), error replies (431, 432, 433)
      - Skeleton provides: `handle_nick()`, `validate_nickname()`, 3 error reply procs
    - **Clause 2**: USER command — ✅ aligned
      - Tests expect: param count validation, already-registered check, error replies (461, 462)
      - Skeleton provides: `handle_user()`, `validate_user_params()`, 2 error reply procs
    - **Clause 3**: Registration sequence — ✅ aligned
      - Tests expect: NICK+USER in either order → 4 welcome replies (001-004)
      - Skeleton provides: `send_welcome()` orchestrator, 4 individual RPL procs, `RegistrationState` enum
    - **Clause 4**: Message format — ✅ aligned
      - Tests expect: CRLF termination, trailing params with `:`
      - Skeleton provides: `Message` struct, `message_parse()`, `message_format()`
    - **Clause 5**: Validation rules — ✅ aligned
      - Tests expect: nickname (empty, ≤16, no digit prefix, no spaces), USER param count ≥4
      - Skeleton provides: `validate_nickname()`, `validate_user_params()`, `MAX_NICKNAME_LENGTH`
    - **Clause 6**: Error reply format — ✅ aligned
      - Tests expect: `*` as target when no nickname, attempted nickname in 432/433, command name in 461
      - Skeleton provides: error reply procs with client parameter
  - **Agent Crash Note**
    - Agent `a313cd9` crashed with platform error: `classifyHandoffIfNeeded is not defined`
    - Crash happened after writing `docs/contract.md` and `[[Log — S4 Contract: Connection]]`
    - This Logseq page was **not** created by the agent — reconstructed by orchestrator
    - **Evidence for [[H3 — Logseq Traceability]]**: persistent logs survived agent crash, ephemeral returns would not have
