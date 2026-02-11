- # Stage 4 — Contract: Crash Fix #contract #crash-fix
  type:: contract
  feature:: crash-fix
  stage:: S4
  bead:: irc-udf
  date:: 2026-02-11
  - ## Contract Clauses
    - ### C1: No read-after-free in map key cleanup
      - When removing an empty channel from `server.channels`, the map key MUST NOT be read (hashed, compared) after being freed
      - **Required pattern**: `delete_key(&server.channels, ...)` BEFORE `delete(key_string)`
      - Applies to: `server_remove_client_from_channels` (server.odin:466-472) AND `handle_part` (handlers.odin:583-589)
    - ### C2: Returned channel_names array must contain valid strings
      - `server_remove_client_from_channels` returns `[dynamic]string` — all strings in it must be valid (not dangling) when returned
      - **Required pattern**: Clone strings into the return array, OR ensure source strings are not freed before return
      - Caller is responsible for freeing returned cloned strings AND the dynamic array
    - ### C3: Each allocation freed exactly once
      - **Alloc A** (server.channels key): Freed when channel is destroyed and removed from server map — one code path only
      - **Alloc B** (client.channels key): Freed in `server_remove_client_from_channels` key cleanup loop (lines 477-479) — `client_destroy` must NOT re-free (guarded by `clear()`)
      - **Alloc C** (channel.name): Freed by `channel_destroy` — one code path only
    - ### C4: `client_destroy` is safe after `server_remove_client_from_channels`
      - After `server_remove_client_from_channels` runs, `client.channels` map must be empty (cleared)
      - `client_destroy` iterating an empty map is a no-op — safe
  - ## Odin Unit Test Requirements
    - ### T1: Test cleanup of empty channel after client removal
      - Setup: server with one channel, one client in it
      - Action: `server_remove_client_from_channels`
      - Assert: server.channels is empty, client.channels is empty, returned array has channel name
    - ### T2: Test cleanup with multiple channels, mixed empty/non-empty
      - Setup: 2 channels, client in both, another client in one
      - Action: `server_remove_client_from_channels`
      - Assert: empty channel destroyed, non-empty channel kept, returned array has both names
      - **This test already exists** (test_server_remove_client_from_channels, server.odin:486)
    - ### T3: Test repeated cleanup cycles don't corrupt state
      - Setup: server
      - Loop 5 times: create client, create channel, add to both maps, call `server_remove_client_from_channels`, then call equivalent of `client_destroy` cleanup
      - Assert: no crash, server.channels empty after each cycle
      - **This is the KEY new test** — exercises the alloc/free cycle multiple times
    - ### T4: Test returned strings are valid (not dangling)
      - After `server_remove_client_from_channels`, verify returned strings can be read/compared
      - Assert string content matches expected channel names
  - ## Fix Scope
    - **Files to modify**:
      - `src/server.odin` — `server_remove_client_from_channels` (fix key cleanup order, clone return strings)
      - `src/handlers.odin` — `handle_part` (fix key cleanup order — same pattern)
    - **Files NOT to modify**:
      - `src/client.odin` — `client_destroy` is already safe (guarded by `clear()`)
      - `src/channel.odin` — `channel_destroy` is correct
  - ## Links
    - Root cause: [[Log — S3 Root Cause: Crash Fix]]
    - BDD scenario: [[Log — S2 Keyword TDD: Crash Fix]]
