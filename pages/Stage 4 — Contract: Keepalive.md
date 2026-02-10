- **Stage 4 — Contract: Keepalive** #stage/4 #feature/keepalive
  type:: stage
  status:: complete
  stage:: 4
  feature:: [[Keepalive]]
  agent:: stage-4-contract
  hypothesis:: [[H1 — Idiomatic Odin]], [[H2 — Pipeline Trust]], [[H3 — Logseq Traceability]]
  detail-log:: [[Log — S4 Contract: Keepalive]]
  input:: [[Stage 3 — Architecture: Keepalive]], features/keepalive.feature, tests/steps/keepalive_steps.py, tests/mock_irc_server.py, tests/server_backend.py
  output:: docs/contract.md (appended), [[Log — S4 Contract: Keepalive]]
  - **Summary**
    - Verified S3 skeleton constraint: all procs are TODO-only ✅
    - Established 5 contract clauses for PING/PONG protocol
    - All Python tests and Odin skeleton are aligned — no conflicts
    - ServerBackend interface complete — no gaps for S6
    - Appended Keepalive contract to docs/contract.md
  - **Skeleton Verification Result**
    - ✅ PASS — S3 skeleton constraint maintained
    - **Procs checked**: handle_ping, handle_pong, send_pong_reply, dispatch_command
    - No implementations found — only TODO comments and routing logic
  - **Contract Clauses Established**
    - **Clause 1**: PING with token → PONG with token
      - Input: `PING <token>\r\n`
      - Output: `PONG localhost :<token>\r\n`
      - Status: ✅ ALIGNED
    - **Clause 2**: PING without token → PONG without colon
      - Input: `PING\r\n`
      - Output: `PONG localhost\r\n`
      - Status: ✅ ALIGNED
    - **Clause 3**: Multiple PINGs → Independent PONGs
      - Each PING processed independently, no state
      - Status: ✅ ALIGNED
    - **Clause 4**: Client PONG → No-op
      - Input: `PONG <token>\r\n`
      - Output: None (no response, no error)
      - Status: ✅ ALIGNED
    - **Clause 5**: Server hostname → Literal "localhost"
      - PONG always uses "localhost" as server hostname
      - Status: ✅ ALIGNED
  - **ServerBackend Interface Status**
    - `send_ping` — ✅ Implemented in MockBackend and RealBackend
    - `send_pong` — ✅ Implemented in MockBackend and RealBackend
    - **No gaps for S6** — Integration tests can run immediately
  - **Message Format Verification**
    - PONG with token: `PONG localhost :<token>\r\n` — ✅ ALIGNED
    - PONG without token: `PONG localhost\r\n` — ✅ ALIGNED
    - `message_format` proc will produce correct output (proven pattern)
  - **Conflicts Found**
    - None — All clauses aligned between Python tests and Odin skeleton
  - **Gaps Flagged**
    - None — ServerBackend interface complete for S6
  - **Confidence Levels**
    - **S5 Implementation**: HIGH (95%)
      - Skeleton constraint verified
      - TODOs are clear and specific
      - Message format pattern proven
      - Only minor risk: Conditional token logic
    - **S6 Integration**: HIGH (95%)
      - Backend implementations complete
      - No multi-client notification needed
      - Only minor risk: Timeout tuning
  - **Implementation Notes**
    - No string cloning needed (token is transient)
    - Conditional logic: Check `len(message.params) > 0` for token presence
    - Use `message_format` for PONG reply (proven pattern)
    - `handle_pong` intentionally empty (no-op)
  - **Hypothesis Evidence**
    - **H1 — Idiomatic Odin**: POSITIVE
      - Skeleton uses explicit procs, no OOP, data-oriented
      - Conditional logic is clear and simple
      - String lifetime is straightforward
    - **H2 — Pipeline Trust**: POSITIVE
      - S3 skeleton constraint maintained
      - S4 caught no violations
      - Contract is clear and testable
    - **H3 — Logseq Traceability**: POSITIVE
      - Full contract details captured in [[Log — S4 Contract: Keepalive]]
      - Cross-references to S3, feature file, test files
  - **Next Stage**
    - Stage 5 (Implementation) will:
      - Implement `handle_ping` (extract token, call send_pong_reply)
      - Implement `send_pong_reply` (format PONG message, send via client_send)
      - Keep `handle_pong` as no-op with comment
      - Add unit tests for each proc (follow TDD cycles)
      - Verify no regressions (odin test src/)
