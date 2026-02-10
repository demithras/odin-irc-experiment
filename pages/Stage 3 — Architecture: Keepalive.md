- **Stage 3 — Architecture: Keepalive** #stage/3 #feature/keepalive
  type:: stage
  status:: complete
  stage:: 3
  feature:: [[Keepalive]]
  agent:: stage-3-architecture
  hypothesis:: [[H1 — Idiomatic Odin]], [[H2 — Pipeline Trust]]
  detail-log:: [[Log — S3 Architecture: Keepalive]]
  input:: [[features/keepalive.feature]]
  output:: src/handlers.odin, src/replies.odin
  - **Summary**
    - Designed skeleton architecture for PING/PONG keepalive feature
    - Added proc skeletons: handle_ping, handle_pong, send_pong_reply
    - Updated dispatch table to route PONG command
    - All code is skeleton-only (TODO comments, no implementations)
    - Baseline tests preserved: 54 pass
  - **Structs Created**
    - None (no new data structures needed for Keepalive)
  - **Procs Created**
    - **handle_ping** in `src/handlers.odin`
      - Signature: proc(server: ^Server, client: ^Client, message: ^Message)
      - Purpose: Process PING command, respond with PONG
      - TODOs: Extract token, conditionally format reply
    - **handle_pong** in `src/handlers.odin`
      - Signature: proc(server: ^Server, client: ^Client, message: ^Message)
      - Purpose: Process client PONG (no-op in MVP)
      - TODOs: Document future keepalive tracking use
    - **send_pong_reply** in `src/replies.odin`
      - Signature: proc(client: ^Client, token: string)
      - Purpose: Format and send PONG reply with optional token
      - TODOs: Build message, use message_format, send via client_send
  - **Procs Modified**
    - **dispatch_command** in `src/handlers.odin`
      - Added PONG case to switch statement
      - Routes PONG messages to handle_pong
  - **Architectural Decisions**
    - Decision 1: Use send_pong_reply helper (follows reply pattern)
    - Decision 2: Conditional token logic in handle_ping
    - Decision 3: handle_pong as no-op with future-use comment
    - Decision 4: Explicit PONG dispatch case
    - Decision 5: Single send_pong_reply proc with empty string check
    - See [[Log — S3 Architecture: Keepalive]] for rationale
  - **Compilation Verification**
    - odin check src/ → SUCCESS
    - odin test src/ → SUCCESS (54 tests pass)
    - No regressions introduced
  - **Hypothesis Evidence**
    - **H1 — Idiomatic Odin**: POSITIVE
      - Skeleton follows Odin patterns: explicit procs, no OOP, data-oriented
      - Signature design matches existing handle_* and send_* conventions
      - TODO comments are clear and implementation-agnostic
    - **H2 — Pipeline Trust**: POSITIVE
      - Skeleton-only constraint maintained (no implementations)
      - S4 Contract stage can verify TODO-only bodies
      - S5 Implementation stage has clear skeleton to fill via TDD
  - **Next Stage**
    - Stage 4 (Contract) will verify:
      - Proc bodies contain only TODO comments (no implementations)
      - Python tests and Odin procs agree on PONG format
      - Token handling logic is testable
