- **Log — S6 Integration: Race Fix** #log/detail #stage/6
  type:: log
  status:: complete
  stage:: 6
  feature:: [[Race Fix]]
  bead:: [[irc-slw]]
  summary-page:: [[Stage 6 — Integration: Race Fix]]
  - **Build Server** #build
    - Command: `odin build src/ -out:irc-server`
    - Result: SUCCESS (binary compiled cleanly)
  - **BDD Integration Test — Round 1 (Pre-Fix)** #bdd/integration
    - **Test Run 1: Full Suite (63 scenarios)**
      - Command: `.venv/bin/python -m pytest tests/steps/ --real-server -v`
      - Duration: 60.11 seconds
      - Result: 62 PASSED, 1 FAILED
      - Failed test: `test_server_survives_repeated_connectjoinquit_cycles`
      - Failure reason: `ConnectionRefusedError: [Errno 61] Connection refused`
      - Conclusion: Server crashes under stress test
    - **Test Run 2: Isolated Stress Test**
      - Result: PASSED (fresh server handles it, but fails 4/5 times in loop)
    - **Concurrent Stress Test Script** (`tests/stress_test_race.py`)
      - Result: FAILED — server crashes after ~24 rapid connections
  - **Root Cause Investigation** #diagnosis #critical-bug
    - **Initial hypothesis (Session 1)**: G6 fix caused regression
    - **Disproved**: S4 code (pre-S5) also crashes 4/5 runs → pre-existing bug
    - **Heisenbug characteristics**:
      - ASAN build: test PASSES (timing changed by instrumentation)
      - TSAN build: test PASSES (timing changed by instrumentation)
      - Debug prints: test PASSES (I/O adds implicit synchronization)
    - **LLDB crash backtrace**:
      - `malloc: pointer being freed was not allocated`
      - Crash at `client_destroy → delete(client.realname)` (client.odin:43)
      - Client pointer corrupted: `0x00000009654000a8` (not a valid heap address)
      - String data garbage: `(data = "\f\x80\U00000004", len = 13)` — len matches "Stress_X User"
      - Thread #5 (socket 7) crashing, threads #2-4 alive (sockets 4-6 in recv_tcp)
  - **Root Cause Found** #root-cause
    - **Bug class**: Same as [[irc-udf]] — `delete(key)` before `delete_key(&map, key)` in map cleanup
    - **Mechanism**: `delete_key` internally hashes and compares stored keys. After `delete(key)` frees the key's string data, another thread's `malloc()` can reuse that address. `delete_key`'s comparison reads reused memory → fails → dangling entry stays in map with freed pointers. Subsequent map operations (insert, lookup, rehash) read dangling entries, progressively corrupting the allocator's metadata.
    - **Why Heisenbug**: The window between `delete(key)` and `delete_key` is nanoseconds. Only triggers when another thread's allocation lands at the exact same address in that window. ASAN/TSAN/debug prints all change allocation timing enough to close the window.
    - **Three instances found**:
      1. `server.odin:188-194` — `server_handle_client` nickname cleanup — **triggers on every QUIT**
      2. `server.odin:289-296` — `server_unregister_client` — dead code but same bug
      3. `client.odin:200-206` — `client_leave_channel` — triggers on every PART
    - **The irc-udf fix only covered channel map keys** — nickname map keys and client channel keys were missed
  - **Fix Applied** #fix
    - **Human Decision**: Orchestrator applied fix directly (no S5 TDD round) because:
      1. Trivial pattern correction (swap 2 lines to match validated irc-udf pattern)
      2. Pre-existing bug, not introduced by S5
      3. Full S5 cycle for a 2-line swap would be pure ceremony
    - **Pattern**: `delete(key)` → `delete_key()` changed to save key → `delete_key()` → `delete(key)`
    - Files modified: `src/server.odin` (2 instances), `src/client.odin` (1 instance)
  - **BDD Integration Test — Round 2 (Post-Fix)** #bdd/integration
    - **Odin unit tests**: 68/68 pass
    - **Build**: SUCCESS
    - **Stress test loop (5 runs)**:
      - Run 1: PASS
      - Run 2: PASS
      - Run 3: PASS
      - Run 4: PASS
      - Run 5: PASS
      - **5/5 PASS** (previously 0/5 at HEAD, 1/5 at S4)
    - **Full BDD + unit test suite**:
      - Command: `.venv/bin/python -m pytest tests/ --real-server -v`
      - Result: **139 passed** (63 BDD + 68 unit + 8 backend tests)
      - Duration: 98.14 seconds
      - Zero failures
  - **Conclusion** #s6/integration #success
    - Integration test result: **PASSED**
    - All 63 BDD scenarios pass (including stress test)
    - 5/5 stress test loop passes (was 0/5)
    - Root cause identified and fixed
    - G5 + G6 race fixes validated correct
    - Pre-existing nickname key free-ordering bug resolved
