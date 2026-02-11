- # Exploratory Testing — MCP Session 1
  tags:: #testing/exploratory, #session/SES-20260211-02
  date:: 2026-02-11
  tool:: [[IRC Explorer MCP Server]]
  agent:: Sonnet (autonomous, 50-scenario budget)
  server-status:: crashed at scenario 19
  - ## Context
    - All 5 features complete: Connection, Channels, Messaging, Keepalive, Disconnection
    - 62 BDD integration scenarios passing
    - First exploratory testing session using [[IRC Explorer MCP Server]]
    - Agent given 50-scenario budget, server crashed at #19
  - ## Manual E2E (Human)
    - Verified all 5 features via `ncat --crlf localhost 6667`
    - Note: macOS `nc` sends bare `\n` — server requires `\r\n` (RFC 2812 compliant)
    - Connection (NICK+USER → 001-004) ✅
    - Channels (JOIN → NAMREPLY) ✅
    - Messaging (PRIVMSG → delivery to other members) ✅
    - Keepalive (PING → PONG) ✅
    - Disconnection (QUIT → ERROR :Closing Link + broadcast) ✅
  - ## Agent Exploratory Results
    - ### Scenario Table
      - | # | Scenario | Verdict |
        |---|----------|---------|
        | 1 | Duplicate NICK | PASS |
        | 2 | Empty NICK | PASS |
        | 3 | Very long NICK (100+ chars) | PASS |
        | 4 | NICK with special chars (`!@#$%`) | **BUG #1** |
        | 5 | Commands before registration | SKIP |
        | 6 | JOIN without `#` prefix | PASS |
        | 7 | JOIN auto-creates channel | PASS |
        | 8 | PART channel not joined | PASS |
        | 9 | PRIVMSG nonexistent user | PASS |
        | 10 | PRIVMSG nonexistent channel | PASS |
        | 11 | PRIVMSG empty message | PASS |
        | 12 | PRIVMSG to yourself | INTERESTING |
        | 13 | Unknown command (FOOBAR) | **BUG #2** |
        | 14 | Very long message (500+ chars) | PASS |
        | 15 | Multiple PINGs rapid-fire | PASS |
        | 16 | QUIT no message | PASS |
        | 17 | QUIT then send more | PASS |
        | 18 | Double QUIT | PASS |
        | 19 | 3-user channel broadcast | PASS |
        | 20+ | Remaining | BLOCKED by crash |
    - ### Stats
      - 19 scenarios executed, 15 PASS, 1 SKIP, 1 INTERESTING, 3 BUGS
      - Hit rate: 3/19 = 16%
  - ## Bugs Found
    - ### BUG #1 — Invalid Nickname Characters Accepted
      id:: bug-nick-validation
      severity:: medium
      - Server accepts NICK with `!@#$%` characters
      - Expected: ERR_ERRONEUSNICKNAME (432)
      - Actual: Welcome messages sent, nickname registered
      - Impact: Breaks `nick!user@host` hostmask parsing (RFC 2812 Section 2.3.1)
    - ### BUG #2 — Unknown Commands Silently Ignored
      id:: bug-unknown-cmd
      severity:: low
      - Server sends no response to unrecognized commands (e.g., `FOOBAR`)
      - Expected: ERR_UNKNOWNCOMMAND (421) — `:server 421 <nick> <command> :Unknown command`
      - Actual: No response
      - Impact: Clients can't distinguish unsupported commands from network issues
    - ### BUG #3 — Server Crash on Multi-Client Quit (CRITICAL)
      id:: bug-crash-quit
      severity:: critical
      - `malloc: *** pointer being freed was not allocated`
      - Address `0x32568a3d075a7b41` is garbage — suggests use-after-free or double-free
      - Trigger: Multiple clients joining channels and quitting in sequence
      - Crashed after ~19 scenarios with repeated connect/join/quit cycles
      - Likely in channel cleanup path — freeing shared member list or client string twice
      - Related: [[String Lifetime Audit]] (SES-20260209-02) covered string slices but not dynamic array cleanup
  - ## Observations
    - PRIVMSG to yourself echoes back — unusual but not necessarily wrong (RFC doesn't explicitly forbid it)
    - Server handles most error cases correctly (duplicate nick, empty nick, long nick, bad channel names, unauthorized PART)
    - Crash is cumulative — happened after 19th scenario, not on first quit
    - Pre-existing BDD scenarios don't cover nickname validation edge cases or unknown commands
  - ## Next Steps
    - Root-cause BUG #3 (crash) — inspect Odin cleanup code for double-free
    - Fix via S5 TDD pipeline (RED test → GREEN fix)
    - Re-run exploratory session to complete remaining 31 scenarios
