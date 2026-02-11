- **Pipeline Overview** #pipeline #dashboard
  status:: in-progress
  approach:: iterative (per-feature)
  hypotheses:: [[H1 — Idiomatic Odin]], [[H2 — Pipeline Trust]], [[H3 — Logseq Traceability]]
  - **Hypotheses Under Test**
    - [[H1 — Idiomatic Odin]]: Agentic architecture → good code in unfamiliar language
      evidence:: **POSITIVE WITH CONSTRAINTS** — Disconnection: Zero string bugs after audit (Part A + Part B clean); new bug class found: ordering bugs (unit tests pass, integration fails); constraint: requires audits for string lifetime AND integration testing for proc call ordering; bug progression: 4 string bugs found before audits, 0 string bugs after audits, 1 ordering bug (Disconnection)
    - [[H2 — Pipeline Trust]]: Full BDD→TDD pipeline → trustable to AI agents
      evidence:: **VALIDATED FOR CORRECTNESS, FRICTION FOR DIAGNOSIS** — Disconnection: Pipeline converges to correct solution (62/62 PASS eventually) but needed 3 rounds (S5: 275K tokens, S6: 195K tokens vs Keepalive: ~180K total); agents cannot reliably distinguish server bugs from test infrastructure bugs; orchestrator violated protocol (Entry 11) to manually diagnose; bug progression: Connection (1), Channels (3), Messaging (1), Keepalive (0), Disconnection (1 ordering + 1 test infra); conclusion: trustable for correctness, NOT trustable for autonomous diagnosis
    - [[H3 — Logseq Traceability]]: Agents → meaningful Logseq traceability graph
      evidence:: **POSITIVE — PATTERN HOLDS** — All 6 Disconnection stages produced persistent logs (detail + summary); pattern validated across all 5 features; traceability maintained even during multi-round debugging (S5 had 3 rounds, all logged); all logs in pages/ (Entry 14 migration complete)
  - **Completed Stages (All Features)**
    - [[Stage 0 — Interview]] #stage/0
      status:: completed
    - [[Stage 1 — Features]] #stage/1
      status:: completed
  - **Iterative Feature Pipeline** (Stages 2–6 per feature)
    - **Feature: Connection** `irc-l8z`
      - `irc-418` S2 Keyword TDD — ✅ complete (9 unit tests, 7 BDD scenarios)
      - `irc-drl` S3 Architecture — ✅ complete (7 Odin files, 10 decisions logged)
      - `irc-7e0` S4 Contract — ✅ complete (6 clauses, all aligned; agent crashed, page reconstructed)
      - `irc-s3r` S5 Implementation — ✅ complete (12 TDD cycles, 12 Odin tests, binary builds)
      - `irc-oh4` S6 Integration — ✅ complete (7/7 scenarios pass, 1 bug fix applied)
      - `irc-zco` S7 Retro — ✅ complete (analysis done, improvements applied)
    - **Feature: Channels** `irc-243`
      - `irc-qtd` S2 Keyword TDD — ✅ complete (12 TDD cycles, 12 new unit tests, 7 BDD scenarios)
      - `irc-a2y` S3 Architecture — ✅ complete (Channel struct, 10 decisions, full handler impls — over-delivered)
      - `irc-5jw` S4 Contract — ✅ complete (no conflicts, 7 formats aligned, RealBackend gap flagged)
      - `irc-uv1` S5 Implementation — ✅ complete (37 Odin tests, 13 passed first run + 3 bug fixes routed from S6)
      - `irc-q9d` S6 Integration — ✅ complete (7/7 scenarios pass, 3 bugs fixed: irc-qhr, irc-zfb, irc-p45)
      - `irc-3ck` S7 Retro — ✅ complete (6 improvements applied, hypothesis evidence updated)
    - **Feature: Messaging** `irc-97w`
      - `irc-4yf` S2 Keyword TDD — ✅ complete (8 TDD cycles, 54 unit + 22 BDD)
      - `irc-s5h` S3 Architecture — ✅ complete (skeleton-only ✅, 7 decisions)
      - `irc-468` S4 Contract — ✅ complete (7 clauses, RealBackend gap flagged)
      - `irc-2u2` S5 Implementation — ✅ complete (6 TDD cycles, 13 new tests, string audit ✅)
      - `irc-isn` S6 Integration — ✅ complete (8/8 scenarios, 1 bug in existing code: irc-qo0)
      - `irc-5z4` S7 Retro — ✅ complete (4 improvements applied, hypothesis evidence updated)
    - **Feature: Keepalive** `irc-b9h`
      - `irc-hfq` S2 Keyword TDD — ✅ complete (6 TDD cycles, 5 new unit tests, 5 BDD scenarios)
      - `irc-7ps` S3 Architecture — ✅ complete (skeleton-only ✅, 5 decisions, 3 procs)
      - `irc-mvo` S4 Contract — ✅ complete (5 clauses, skeleton verified ✅, no gaps)
      - `irc-pyt` S5 Implementation — ✅ complete (3 TDD cycles, 5 new tests, string audit ✅)
      - `irc-ism` S6 Integration — ✅ complete (5/5 scenarios pass, 49/49 full regression, 0 bugs)
      - `irc-nzs` S7 Retro — ✅ complete (zero bugs, pipeline mature, no protocol changes)
    - **Feature: Disconnection** `irc-zpw`
      - `irc-0xb` S2 Keyword TDD — ✅ complete (7 TDD cycles, 9 new unit tests, 6 BDD scenarios)
      - `irc-rp3` S3 Architecture — ✅ complete (skeleton-only ✅, 8 decisions, 5 procs)
      - `irc-95i` S4 Contract — ✅ complete (6 clauses, skeleton verified ✅, no gaps)
      - `irc-8g7` S5 Implementation — ✅ complete (5 TDD cycles initial + 2 bug fix rounds, 69 Odin tests, string audit ✅)
      - `irc-fd0` S6 Integration — ✅ complete (6/6 scenarios pass, 62/62 full regression, 1 ordering bug + 1 test infra bug)
      - `irc-j60` S7 Retro — ✅ complete (3 protocol improvements: S6 diagnostic protocol, S5 bug prompt format, ordering bug docs)
    - **Bug Fix: Crash (Double-Free)** `irc-udf`
      - S2 BDD Scenario — ✅ complete (1 stress scenario: 20 connect-join-quit cycles)
      - S3 Root Cause — ✅ complete (use-after-free in map key cleanup, same bug in 2 locations)
      - S4 Contract — ✅ complete (4 clauses: no read-after-free, valid return strings, single-owner, safe client_destroy)
      - S5 TDD Fix — ✅ complete (reorder delete_key before delete(key), clone return strings, 70 Odin tests)
      - S6 Integration — ✅ complete (63/63 scenarios pass, 0 S6 bugs)
      - S7 Retro — ✅ complete (map key ordering = new bug class, S3 high-ROI for bug fixes)
  - **Agent Files** (`.claude/agents/`)
    - `stage-2-keyword-tdd.md` — strict TDD protocol for step definitions
    - `stage-3-architecture.md` — Odin skeleton design
    - `stage-4-contract.md` — protocol contract generation
    - `stage-5-implementation.md` — Odin TDD implementation
    - `stage-6-integration.md` — BDD integration testing
    - `stage-7-retro.md` — iteration retrospective, updates agents/skills/CLAUDE.md
  - **Logs**
    - [[Human Decisions]] — append-only record of every human intervention
