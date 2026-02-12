- **Stage 5 — Implementation: Race Fix** #stage/5 #complete
  type:: stage-summary
  status:: complete
  stage:: 5
  feature:: [[Race Fix]]
  detail-log:: [[Log — S5 Implementation: Race Fix]]
  - **Contract Clauses Implemented**
    - [[C1-G5]]: `handle_privmsg` user path — direct map lookup under full lock scope
    - [[C2-G5]]: Removed `server_find_client_by_nickname` and associated tests
    - [[C3-G6]]: `server_broadcast_quit` — lock held for entire operation
  - **TDD Cycle Summary**
    - **Cycle 1** (C3-G6): Extended `server_broadcast_quit` lock scope from collection-only to collection + format + send
    - **Cycle 2** (C1-G5, C2-G5): Removed `server_find_client_by_nickname`, refactored `handle_privmsg` user path to use direct map lookup under lock
  - **Test Results**
    - Baseline: 70 tests passing
    - After Cycle 1: 70 tests passing
    - After Cycle 2: 68 tests passing (2 tests removed as intended)
    - All remaining tests pass without regression
  - **Files Modified**
    - `/Users/d_surchis/work/mad/irc/src/server.odin`
      - Changed `server_broadcast_quit` to use `defer sync.mutex_unlock` (line 563)
      - Removed `server_find_client_by_nickname` proc
      - Removed `test_server_find_client_by_nickname_found` test
      - Removed `test_server_find_client_by_nickname_not_found` test
    - `/Users/d_surchis/work/mad/irc/src/handlers.odin`
      - Updated `handle_privmsg` user path to hold lock for entire operation
      - Changed to direct `server.nicknames[target]` lookup
  - **Design Invariants Verified** #audit/mutex
    - No `^Client` pointer escapes mutex scope in modified procs
    - `handle_privmsg` user path now matches channel path's lock pattern
    - `server_broadcast_quit` holds lock for entire operation
  - **Build Status**
    - Binary builds successfully: `odin build src/ -out:irc-server`
