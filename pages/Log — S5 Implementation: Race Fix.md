- **Log — S5 Implementation: Race Fix** #log/detail #stage/5
  type:: log
  status:: complete
  stage:: 5
  feature:: [[Race Fix]]
  summary-page:: [[Stage 5 — Implementation: Race Fix]]
  - **TDD Cycles**
    - **Cycle 1**: `server_broadcast_quit()` — extend lock scope (C3-G6) #tdd/cycle
      - **Baseline** — all tests pass before changes
        ```
        [INFO ] --- [2026-02-12 14:37:33] Starting test runner with 14 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-12 14:37:33] The random seed sent to every test is: 3562862475456099. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-12 14:37:33] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-12 14:37:33] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 42 bytes
        [... many socket errors for mock clients ...]
        [WARN ] --- [2026-02-12 14:37:33] <        3B/      550B> <      518B> (    4/    5) :: irc.test_dispatch_command_other_commands_return_false
                +++ leak         3B @ 0xCB30000E8 [server.odin:213:server_register_nickname()]
        [... more socket errors ...]
        Finished 70 tests in 978µs. All tests were successful.
        ```
      - **Fix applied** — changed unlock to defer
        - Changed line 608 from explicit `sync.mutex_unlock(&server.clients_mutex)` at line 622 to `defer sync.mutex_unlock(&server.clients_mutex)` immediately after `sync.mutex_lock`
        - Lock now held through collection (lines 609-621), formatting (lines 624-632), and sending (lines 634-637)
        ```
        [INFO ] --- [2026-02-12 14:37:45] Starting test runner with 14 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-12 14:37:45] The random seed sent to every test is: 3562874880168012. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-12 14:37:45] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-12 14:37:45] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 42 bytes
        [... many socket errors for mock clients ...]
        [WARN ] --- [2026-02-12 14:37:45] <        3B/      550B> <      518B> (    4/    5) :: irc.test_dispatch_command_other_commands_return_false
                +++ leak         3B @ 0xC030000E8 [server.odin:213:server_register_nickname()]
        [... more socket errors ...]
        Finished 70 tests in 11.357ms. All tests were successful.
        ```
    - **Cycle 2**: `handle_privmsg()` + remove `server_find_client_by_nickname()` (C1-G5, C2-G5) #tdd/cycle
      - **Fix applied** — direct map lookup under lock, function removed
        - Removed `server_find_client_by_nickname` proc (lines 217-225)
        - Removed `test_server_find_client_by_nickname_found` test (lines 227-249)
        - Removed `test_server_find_client_by_nickname_not_found` test (lines 251-262)
        - Updated `handle_privmsg` user path (handlers.odin, lines 251-275):
          - Added `sync.mutex_lock(&server.clients_mutex)` / `defer sync.mutex_unlock`
          - Changed `server_find_client_by_nickname(server, target)` to direct `server.nicknames[target]`
          - Lock held through lookup, formatting, and `client_send`
        ```
        [INFO ] --- [2026-02-12 14:38:10] Starting test runner with 14 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-12 14:38:10] The random seed sent to every test is: 3562899509369063. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-12 14:38:10] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-12 14:38:10] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 48 bytes
        [... many socket errors for mock clients ...]
        [WARN ] --- [2026-02-12 14:38:10] <        3B/      550B> <      518B> (    4/    5) :: irc.test_dispatch_command_other_commands_return_false
                +++ leak         3B @ 0xCD30000E8 [server.odin:213:server_register_nickname()]
        [... more socket errors ...]
        Finished 68 tests in 1.027ms. All tests were successful.
        ```
        - **Test count reduced from 70 to 68** (2 tests removed as expected)
  - **Mutex Scope Audit** #audit/mutex
    - **`handle_privmsg` user path**: SAFE
      - Lock acquired at line 252 (handlers.odin)
      - `defer sync.mutex_unlock` at line 253
      - `target_client` pointer obtained at line 256 from `server.nicknames[target]`
      - Pointer used at line 275 (`client_send(target_client, formatted)`)
      - Lock held for entire scope — no escape
      - **Pattern matches channel path** (lines 221-249) which already held lock correctly
    - **`server_broadcast_quit`**: SAFE
      - Lock acquired at line 562 (server.odin)
      - `defer sync.mutex_unlock` at line 563
      - `^Client` pointers collected in `unique_peers` map (lines 565-577)
      - Pointers used at lines 590-592 in send loop
      - Lock held for entire scope — no escape
    - **Collateral check**: No issues
      - No other procs in server.odin or handlers.odin access `server.nicknames` or `server.channels` without holding `clients_mutex`
      - `server_register_nickname`, `server_unregister_client`, `handle_join`, `handle_part`, `handle_quit`, `handle_client_disconnect` all already hold lock correctly
  - **Build Verification**
    ```
    $ odin build src/ -out:irc-server
    (no output — build succeeded)
    ```
