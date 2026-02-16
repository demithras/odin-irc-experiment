- **Stage 6 — Integration: Race Fix** #stage/6 #integration
  type:: stage-summary
  status:: complete
  stage:: 6
  feature:: [[Race Fix]]
  bead:: [[irc-slw]]
  detail-log:: [[Log — S6 Integration: Race Fix]]
  result:: PASSED (63 BDD + stress test 5/5 + 139 total tests)
  - **Summary**
    - S6 initially FAILED: server crashed during BDD stress test (SIGABRT)
    - Root cause: **pre-existing nickname key free-ordering bug** (same class as [[irc-udf]])
    - `delete(key)` before `delete_key()` → use-after-free in map internals → heap corruption
    - Fix: swap to `delete_key()` then `delete(key)` in 3 locations
    - Post-fix: **5/5 stress test loop, 139/139 total tests**
  - **Test Results**
    - Odin unit tests: 68/68 PASS
    - BDD scenarios: 63/63 PASS (including stress test)
    - Full suite (BDD + unit): 139/139 PASS
    - Stress test stability: 5/5 consecutive runs PASS
  - **Bugs Found and Fixed**
    - **Pre-existing bug: nickname/channel key free ordering**
      - Same class as [[irc-udf]] (P0 crash fix)
      - `delete(key)` frees map key string, then `delete_key()` reads freed memory
      - Three instances: `server_handle_client` nickname cleanup, `server_unregister_client`, `client_leave_channel`
      - Heisenbug: ASAN/TSAN/debug prints all mask it by changing allocation timing
      - **Fixed by orchestrator directly** (Human Decision — pattern too trivial for full S5 TDD)
    - **G5 + G6 race fixes (from S5) validated correct**
      - No regressions from S5 changes
      - `handle_privmsg` mutex scope (G5): Working as designed
      - `server_broadcast_quit` mutex scope (G6): Working as designed
  - **Key Insight** #lesson
    - **The irc-udf crash fix only covered channel map keys** — the same bug existed in nickname map keys and client channel keys. Need a systematic audit pattern for this class of bug (see S7 recommendations).
    - **Heisenbug diagnostics require LLDB + static analysis** — sanitizers and debug prints change timing enough to mask timing-dependent heap corruption.
    - **Stress test 5x loop is essential** — single run is insufficient for concurrency bugs (single run passed even with bug)
  - **Human Decision**
    - Fix applied directly by orchestrator instead of routing to S5
    - Reason: trivial 2-line pattern swap matching validated irc-udf fix
    - Logged in [[Human Decisions]]
  - **Evidence for Hypotheses** #hypothesis-evidence
    - **H1 — Idiomatic Odin**: Negative signal — same bug class recurred because audit was incomplete
    - **H2 — Pipeline Trust**: Positive — S6 stress test caught the pre-existing bug
    - **H3 — Logseq Traceability**: Positive — crash investigation fully documented
  - **Related Pages**
    - [[Log — S6 Integration: Race Fix]] — full test output and crash analysis
    - [[Stage 5 — Implementation: Race Fix]] — S5 TDD fixes (G5, G6)
    - [[Pipeline Overview]] — project status
    - [[irc-slw]] — race fix bead
    - [[irc-udf]] — original crash fix (same bug class)
