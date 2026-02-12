- **Stage 4 — Contract: Race Fix** #stage/4 #race-fix
  type:: summary
  status:: complete
  stage:: 4
  feature:: [[Race Fix]]
  detail-log:: [[Log — S4 Contract: Race Fix]]
  bead-id:: irc-slw
  - **Summary**
    - S4 Contract agent appended race condition fix clauses to `docs/contract.md`
    - Two race conditions addressed:
      - **G5**: `handle_privmsg` user path escapes `^Client` pointer after mutex release
      - **G6**: `server_broadcast_quit` releases mutex before sending to collected peers
    - Fix approach: Extend mutex scope to cover full operation (lookup → format → send)
    - Four contract clauses added:
      - **C1-G5**: Extend lock scope in handle_privmsg user path
      - **C2-G5**: Remove or document server_find_client_by_nickname
      - **C3-G6**: Extend lock scope in server_broadcast_quit
      - **C4-General**: Design invariant — no pointer escape after mutex release
  - **Deliverables**
    - `docs/contract.md` — Race Fix section appended (lines 1533-1574)
    - `pages/Log — S4 Contract: Race Fix.md` — Detail log with clause-by-clause breakdown
    - `pages/Stage 4 — Contract: Race Fix.md` — This summary page
  - **Key Decisions**
    - Extend lock scope (Approach A) over alternatives (socket cloning, refcounting)
    - Rationale: Simplicity, matches existing patterns (handle_join, handle_part)
    - Performance acceptable: Mutex held during brief socket writes
  - **Next Steps**
    - S5 Implementation agent implements fixes per contract clauses
    - G5 fix: Modify handlers.odin ~lines 250-270
    - G6 fix: Modify server.odin ~lines 608-637
    - Existing unit tests should pass (no new tests needed)
  - **Links**
    - Previous stage: [[Stage 3 — Architecture: Race Fix]]
    - Detail log: [[Log — S4 Contract: Race Fix]]
    - Next stage: S5 Implementation (to be created)
    - Feature overview: [[Race Fix]]
    - Project dashboard: [[Pipeline Overview]]
