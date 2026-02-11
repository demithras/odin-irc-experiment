- **Log — S5 Implementation: Disconnection** #log/detail #stage/5
  type:: log
  status:: complete
  stage:: 5
  feature:: [[Disconnection]]
  summary-page:: [[Stage 5 — Implementation: Disconnection]]
  - **TDD Cycles**
    - **Cycle 1**: `send_error_closing_link()` #tdd/cycle
      - **RED** — `test_send_error_closing_link_execution`
        ```
        [INFO ] --- [2026-02-11 11:27:25] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:27:25] The random seed sent to every test is: 3465054536020326. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:27:25] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:27:25] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]

        Finished 1 test in 222µs. The test was successful.
        ```
        Note: TODO proc is no-op, so test passes even before implementation
      - **GREEN** — implemented `send_error_closing_link()`
        ```
        [INFO ] --- [2026-02-11 11:27:37] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:27:37] The random seed sent to every test is: 3465066232826687. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:27:37] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:27:37] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 46 bytes

        Finished 1 test in 299µs. The test was successful.
        ```
        Socket error expected (no real socket), test passes
      - **REFACTOR** — none
    - **Cycle 2**: `server_remove_client_from_channels()` #tdd/cycle
      - **RED** — `test_server_remove_client_from_channels`
        ```
        [INFO ] --- [2026-02-11 11:28:00] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:28:00] The random seed sent to every test is: 3465089182213858. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:28:00] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:28:00] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [ERROR] --- [2026-02-11 11:28:00] [server.odin:488:test_server_remove_client_from_channels()] Client.channels should be cleared
        [ERROR] --- [2026-02-11 11:28:00] [server.odin:489:test_server_remove_client_from_channels()] Should return 2 channel names
        [ERROR] --- [2026-02-11 11:28:00] [server.odin:492:test_server_remove_client_from_channels()] Empty channel #test1 should be destroyed
        [ERROR] --- [2026-02-11 11:28:00] [server.odin:496:test_server_remove_client_from_channels()] Alice should not be in #test2
        [WARN ] --- [2026-02-11 11:28:00] <       12B/   1.50KiB> <   1.50KiB> (   10/   12) :: irc.test_server_remove_client_from_channels
                +++ leak         6B @ 0x6EC8003C8 [server.odin:467:test_server_remove_client_from_channels()]
                +++ leak         6B @ 0x6EC800748 [server.odin:473:test_server_remove_client_from_channels()]

        Finished 1 test in 654µs. The test failed.
         - irc.test_server_remove_client_from_channels 	Alice should not be in #test2
        ```
        Test failed as expected (TODO returns empty array)
      - **GREEN** — implemented `server_remove_client_from_channels()`
        ```
        [INFO ] --- [2026-02-11 11:28:18] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:28:18] The random seed sent to every test is: 3465107493547398. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:28:18] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:28:18] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]

        Finished 1 test in 553µs. The test was successful.
        ```
        All assertions pass, no memory leaks
      - **REFACTOR** — none
    - **Cycle 3**: `server_broadcast_quit()` #tdd/cycle
      - **RED** — `test_server_broadcast_quit_deduplication`
        ```
        [INFO ] --- [2026-02-11 11:28:39] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:28:39] The random seed sent to every test is: 3465128898083831. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:28:39] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:28:39] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]

        Finished 1 test in 281µs. The test was successful.
        ```
        TODO is no-op, test passes
      - **GREEN** — implemented `server_broadcast_quit()`
        ```
        [INFO ] --- [2026-02-11 11:28:52] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:28:52] The random seed sent to every test is: 3465141891697824. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:28:52] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:28:52] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 42 bytes
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 42 bytes

        Finished 1 test in 10.555ms. The test was successful.
        ```
        Socket errors expected (2 peers), test passes
      - **REFACTOR** — none
    - **Cycle 4**: `handle_quit()` #tdd/cycle
      - **RED** — `test_handle_quit_with_reason`, `test_handle_quit_without_reason`
        ```
        [INFO ] --- [2026-02-11 11:29:21] Starting test runner with 14 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:29:21] The random seed sent to every test is: 3465170704373703. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:29:21] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:29:21] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        ...
        [ERROR] --- [2026-02-11 11:29:21] [handlers.odin:666:test_handle_quit_with_reason()] Alice should be removed from all channels
        [WARN ] --- [2026-02-11 11:29:21] <        5B/   1.14KiB> <   1.14KiB> (    7/    8) :: irc.test_handle_quit_with_reason
                +++ leak         5B @ 0xC160003C8 [handlers.odin:656:test_handle_quit_with_reason()]

        Finished 64 tests in 1.996ms. 1 test failed.
         - irc.test_handle_quit_with_reason                          	Alice should be removed from all channels
        ```
        Test failed as expected (TODO does nothing)
      - **GREEN** — implemented `handle_quit()`
        ```
        [INFO ] --- [2026-02-11 11:29:39] Starting test runner with 2 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:29:39] The random seed sent to every test is: 3465188299534696. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:29:39] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:29:39] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 46 bytes
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 42 bytes
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 38 bytes

        Finished 2 tests in 1.509ms. All tests were successful.
        ```
        All assertions pass
      - **REFACTOR** — none
    - **Cycle 5**: `handle_client_disconnect()` #tdd/cycle
      - **RED** — `test_handle_client_disconnect`
        ```
        [INFO ] --- [2026-02-11 11:29:57] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:29:57] The random seed sent to every test is: 3465206380113060. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:29:57] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:29:57] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [ERROR] --- [2026-02-11 11:29:57] [handlers.odin:752:test_handle_client_disconnect()] Alice should be removed from all channels
        [WARN ] --- [2026-02-11 11:29:57] <        5B/   1.12KiB> <   1.12KiB> (    6/    7) :: irc.test_handle_client_disconnect
                +++ leak         5B @ 0x4568003C8 [handlers.odin:746:test_handle_client_disconnect()]

        Finished 1 test in 685µs. The test failed.
         - irc.test_handle_client_disconnect 	Alice should be removed from all channels
        ```
        Test failed as expected (TODO does nothing)
      - **GREEN** — implemented `handle_client_disconnect()`
        ```
        [INFO ] --- [2026-02-11 11:30:10] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-11 11:30:10] The random seed sent to every test is: 3465219531447772. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-11 11:30:10] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-11 11:30:10] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Error sending to client: Invalid_Argument
        Partial send: sent 0 of 48 bytes

        Finished 1 test in 764µs. The test was successful.
        ```
        Test passes
      - **REFACTOR** — none
  - **String Lifetime Audit**
    - **Part A**: Reviewed new procs `send_error_closing_link`, `server_remove_client_from_channels`, `server_broadcast_quit`, `handle_quit`, `handle_client_disconnect` — Result: All temporary strings (`fmt.aprintf`, `message_format`) properly freed with `defer delete()`. No strings stored (disconnection only removes state).
    - **Part B**: Reviewed existing procs `channel_remove_member`, `channel_destroy`, `message_format`, `client_send` — Result: No bugs found. The `server_remove_client_from_channels` proc correctly frees `client.channels` map keys (cloned strings) before clearing the map.
  - **Final Test Run**
    ```
    [INFO ] --- [2026-02-11 11:30:15] Starting test runner with 14 threads. Set with -define:ODIN_TEST_THREADS=n.
    [INFO ] --- [2026-02-11 11:30:15] The random seed sent to every test is: 3465224343787309. Set with -define:ODIN_TEST_RANDOM_SEED=n.
    [INFO ] --- [2026-02-11 11:30:15] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
    [INFO ] --- [2026-02-11 11:30:15] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
    ...

    Finished 65 tests in 2.884ms. All tests were successful.
    ```
  - **Build Verification**
    ```
    $ odin build src/ -out:irc-server
    (no output — build successful)
    ```
