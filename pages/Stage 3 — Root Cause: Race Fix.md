- **Stage 3 — Root Cause: Race Fix** #stage/3 #feature/race-fix
  type:: stage-summary
  status:: complete
  stage:: 3
  feature:: [[Race Fix]]
  agent:: S3 Architecture
  detail-log:: [[Log — S3 Root Cause: Race Fix]]
  bead:: irc-slw
  - **Summary**
    - Completed comprehensive mutex discipline audit across server.odin, handlers.odin, and client.odin
    - Identified **two confirmed race conditions** (G5, G6) and **zero additional issues**
    - All other mutex usage follows safe patterns: complete operations under lock, no pointer escapes, or contract-based caller-holds-lock
  - **G5: Use-After-Free in handle_privmsg → server_find_client_by_nickname**
    - Root cause: `server_find_client_by_nickname` returns `^Client` pointer after releasing `clients_mutex`
    - Vulnerability window: 19 lines (handlers.odin:252-271) between pointer acquisition and use in client_send
    - Attack vector: Target client disconnects (handle_client_disconnect) during window, frees Client struct, line 271 dereferences freed memory
    - Affected code: handle_privmsg user path (handlers.odin:251-272)
    - Pattern: "Return pointer after unlock" — unique instance confirmed
  - **G6: Use-After-Free in server_broadcast_quit**
    - Root cause: Collects peer `^Client` pointers under lock (lines 608-622), then uses them after unlock (lines 634-637)
    - Vulnerability window: 15 lines (server.odin:622-637) between peer collection and send loop
    - Attack vector: Peer disconnects (handle_client_disconnect) during window, frees peer's Client struct, line 636 dereferences freed memory
    - Affected code: server_broadcast_quit (server.odin:602-638), inherited by handle_quit and handle_client_disconnect
    - Pattern: "Collect pointers under lock, use after unlock" — unique instance confirmed (server_broadcast_to_channel is safe via caller-holds-lock contract)
  - **Collateral Audit Results**
    - Audited all 13 procedures that touch `clients_mutex`
    - Safe patterns confirmed:
      - server_register_nickname — atomic check-and-insert, no pointer return
      - server_unregister_client — complete cleanup under lock
      - handle_join, handle_part — entire operation under lock
      - server_broadcast_to_channel — caller-holds-lock contract (all 3 callers verified)
      - server_remove_client_from_channels — returns cloned strings, not pointers
    - No additional races found beyond G5 and G6
  - **Fix Recommendations**
    - **G5 Fix: Extend lock scope in handle_privmsg**
      - Preferred: Option A (extend lock to cover client_send) for MVP simplicity
      - Alternative: Option B (refcount Client structs) for future scalability
      - Trade-off: Option A increases contention but avoids refcount complexity
    - **G6 Fix: Clone sockets instead of Client pointers**
      - Preferred: Option B (collect socket handles, not pointers)
      - Change `unique_peers` from `map[^Client]bool` to `map[net.TCP_Socket]bool`
      - Sockets are value types — safe to copy, benign failure if closed
      - Clean separation of concerns: no pointer lifetime management
  - **Next Stage: S4 Contract**
    - S4 will formalize fix contracts and update proc signatures/call sites
    - S5 will implement fixes with strict TDD (RED → GREEN cycle per fix)
