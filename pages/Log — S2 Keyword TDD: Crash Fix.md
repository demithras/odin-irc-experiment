- # Log — S2 Keyword TDD: Crash Fix #s2/keyword-tdd #crash/double-free #bdd/scenario
  bead:: [[irc-udf]]
  stage:: 2
  feature:: Disconnection Crash Fix
  status:: ✅ Complete
  date:: [[2026-02-11]]
  - ## Context
    - **Bug**: Server crashes after ~19 connect/join/quit cycles
    - **Root cause**: Double-free in cleanup path (suspected)
    - **Task**: Add stress test scenario to catch crash in integration mode
  - ## Changes Made
    - ### BDD Scenario Added
      - Added new scenario to `features/disconnection.feature`
      - **Name**: "Server survives repeated connect-join-quit cycles"
      - **Steps**:
        - Given a running IRC server
        - When 20 clients connect, join "#stress", and quit in sequence
        - Then a new client "final" can connect and register successfully
        - And "final" can join "#stress"
        - And "final" can send a message to "#stress"
      - **Rationale**: Tests server stability after multiple cleanup cycles
    - ### Step Definitions Added
      - File: `tests/steps/disconnection_steps.py`
      - **New steps**:
        1. `clients_connect_join_quit_sequence(count, channel)` — Sequential stress test
        2. `new_client_can_connect_and_register(client_name)` — Verify server alive
        3. `client_can_join_channel(client_name, channel)` — Verify JOIN works
        4. `client_can_send_message(client_name, channel)` — Verify PRIVMSG works
      - **Design**: Uses 0.1s sleep between cycles for cleanup time
  - ## Test Results
    - ### Mock Tests (Step Definitions)
      - **Command**: `.venv/bin/python -m pytest tests/steps/disconnection_steps.py -v`
      - **Result**: ✅ **14 passed in 2.14s**
      - **New scenario**: `test_server_survives_repeated_connectjoinquit_cycles` PASSED
    - ### Unit Test Suite (Regression)
      - **Command**: `.venv/bin/python -m pytest tests/unit/ -v`
      - **Result**: ✅ **68 passed in 0.06s**
      - **Conclusion**: No regressions introduced
  - ## Observations
    - Mock backend won't reproduce the crash (Python memory model)
    - This scenario is designed to fail in integration mode (`--real-server`)
    - The crash should occur during the 20-cycle stress test
    - The "final" client steps verify server is still alive after stress
  - ## Next Stage
    - [[Stage 3 — Architecture: Crash Fix]] — Root cause analysis
    - Map all allocation/deallocation points in cleanup path
    - Identify double-free location
