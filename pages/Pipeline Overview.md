- **Pipeline Overview** #pipeline #dashboard
  status:: in-progress
  approach:: iterative (per-feature)
  hypotheses:: [[H1 — Idiomatic Odin]], [[H2 — Pipeline Trust]], [[H3 — Logseq Traceability]]
  - **Hypotheses Under Test**
    - [[H1 — Idiomatic Odin]]: Agentic architecture → good code in unfamiliar language
      evidence:: **MIXED** — Positive: S3 data structures correct, S5 string audit works for NEW code (Messaging handle_privmsg clean), S5 TDD implementations idiomatic; Negative: String lifetime blindspot for EXISTING code (4th bug irc-qo0 in Channels code found during Messaging S6), agent doesn't proactively audit existing code; systematic audit needed for entire codebase, not just new features
    - [[H2 — Pipeline Trust]]: Full BDD→TDD pipeline → trustable to AI agents
      evidence:: **VALIDATED WITH CONSTRAINTS** — Messaging iteration validates ALL Channels retro improvements: S3 skeleton-only → S5 genuine TDD (6 cycles), immediate git commits (6 commits), orchestrator role boundaries (no source reads), context window managed (50 min, no overflow); BUT: S5 audit scope needs expansion (new + existing code), S4 needs skeleton verification; key insight: protocols work when followed AND verified; pipeline trustable for single-feature iterations when protocols have both prescription (what to do) and verification (check it was done)
    - [[H3 — Logseq Traceability]]: Agents → meaningful Logseq traceability graph
      evidence:: **POSITIVE — Pattern Holds** — All 6 Messaging stages produced persistent logs (detail + Logseq); S7 retro reconstructed full iteration from artifacts; journal shows real-time orchestrator decisions; pattern established across 2 features (Channels + Messaging); traceability consistent when agents create files directly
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
    - **Feature: Keepalive** `irc-b9h` — waiting
    - **Feature: Disconnection** `irc-zpw` — waiting
  - **Agent Files** (`.claude/agents/`)
    - `stage-2-keyword-tdd.md` — strict TDD protocol for step definitions
    - `stage-3-architecture.md` — Odin skeleton design
    - `stage-4-contract.md` — protocol contract generation
    - `stage-5-implementation.md` — Odin TDD implementation
    - `stage-6-integration.md` — BDD integration testing
    - `stage-7-retro.md` — iteration retrospective, updates agents/skills/CLAUDE.md
  - **Logs**
    - [[Human Decisions]] — append-only record of every human intervention
