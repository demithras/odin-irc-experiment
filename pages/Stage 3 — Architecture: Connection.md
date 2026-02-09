- **Stage 3 — Architecture: Connection** #stage/3 #agent/architecture
  status:: completed
  agent:: sonnet (Opus 4.6 direct call)
  hypothesis:: [[H1 — Idiomatic Odin]], [[H3 — Logseq Traceability]]
  input:: `features/connection.feature`, `tests/steps/connection_steps.py`, `tests/unit/test_irc_client.py`, `tests/irc_client.py`
  output:: `src/*.odin` (7 files), [[Log — S3 Architecture: Connection]]
  bead:: `irc-drl`
  - **Summary**
    - Created Odin skeleton with 7 source files
    - 10 architectural decisions documented in [[Log — S3 Architecture: Connection]]
    - All proc bodies are stubs (panic "TODO") — implementation deferred to Stage 5
    - Compilation verified with `odin check src/` — passes
  - **Source Files Created** #odin/structure
    - `src/main.odin` — Entry point, server initialization
    - `src/server.odin` — Server struct, connection handling, client registry
    - `src/client.odin` — Client struct, registration state machine, send/receive
    - `src/message.odin` — IRC message parsing (prefix, command, params, trailing)
    - `src/handlers.odin` — Command handlers (NICK, USER, PING, PRIVMSG, JOIN, PART, QUIT)
    - `src/replies.odin` — Numeric reply constants and formatters (001-004, 431-433, 461-462)
    - `src/validation.odin` — Nickname and parameter validation
  - **Key Structures** #odin/types
    - `Server` — TCP listener, clients map, nicknames map, mutex, created_time
    - `Client` — socket, nickname, username, realname, hostname, registration state, channels, mutex
    - `RegistrationState` — enum: Unregistered, HaveNick, HaveUser, Registered
    - `Message` — prefix, command, params (dynamic array), trailing
  - **Architectural Patterns** #arch/patterns
    - Thread-per-client model (not thread pool or select/poll) → simplicity for first iteration
    - Registration state machine (enum-based) → handles NICK+USER order independence
    - Centralized message parser → single source of truth for IRC protocol parsing
    - Nickname registry (map) → O(1) duplicate detection
    - Validation module (pure functions) → testable, reusable
    - Dedicated reply formatters → type-safe, RFC 1459 compliant
    - Command dispatch function → single routing entry point
    - Dual send methods → client_send (raw) + client_send_reply (formatted)
    - Two-level mutex → server-level (clients/nicknames) + client-level (fields)
  - **Design Rationale** #arch/decisions
    - All decisions traced to test requirements via [[Log — S3 Architecture: Connection]]
    - Each decision includes: context, options, choice, Odin reference, test reference
    - 10 decisions cover: concurrency, state machine, parsing, nickname registry, validation, replies, dispatch, send abstraction, timestamps, mutex granularity
  - **Compilation Status**
    - ✅ `odin check src/` passes with no errors
    - All procs are stubs — body implementation is Stage 5 work
  - **Traceability** #hypothesis/h3
    - ✅ Decision log created: [[Log — S3 Architecture: Connection]]
    - ✅ Each decision links to Odin code reference (file::struct/proc)
    - ✅ Each decision links to test requirement (feature or test file)
    - ✅ Stage page created with Logseq outliner format
    - ✅ wikilinks to decision log, hypothesis pages, input/output artifacts
  - **Next Stage**
    - Stage 4 (Contract) will map Python test expectations to Odin skeleton
    - Contract will define: data formats, error conditions, state transitions
    - Stage 5 (Implementation) will fill in proc bodies to satisfy contract
