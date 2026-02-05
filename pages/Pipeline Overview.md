- **Pipeline Overview** #pipeline #dashboard
  status:: in-progress
  approach:: iterative (per-feature)
  hypotheses:: [[H1 — Idiomatic Odin]], [[H2 — Pipeline Trust]], [[H3 — Logseq Traceability]]
  - **Hypotheses Under Test**
    - [[H1 — Idiomatic Odin]]: Agentic architecture → good code in unfamiliar language
      evidence:: pending
    - [[H2 — Pipeline Trust]]: Full BDD→TDD pipeline → trustable to AI agents
      evidence:: Stage 1 checkpoint caught Gherkin bug; Stage 2 killed for non-strict TDD
    - [[H3 — Logseq Traceability]]: Agents → meaningful Logseq traceability graph
      evidence:: Human interventions initially not logged — fixed with [[Human Decisions]] log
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
      - `irc-oh4` S6 Integration — blocked by S5
      - `irc-zco` S7 Retro — blocked by S6
    - **Feature: Channels** `irc-243` — waiting
    - **Feature: Messaging** `irc-97w` — waiting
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
