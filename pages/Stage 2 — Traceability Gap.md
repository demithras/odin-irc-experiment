- **Stage 2 — Traceability Gap** #gap #hypothesis/h3
  stage:: 2
  date:: 2026-02-05
  severity:: medium
  - **What happened**
    - S2 Keyword TDD agent completed all 9 TDD cycles correctly
    - Agent returned a summary report to the orchestrator (Opus)
    - Orchestrator verified tests pass (9 unit, 7 BDD) and closed the bead
    - **No persistent log files were created** — the TDD cycle data was ephemeral
  - **What was lost**
    - Exact pytest output for each RED phase (full tracebacks)
    - Exact pytest output for each GREEN phase (pass confirmations)
    - Diffs between RED and GREEN code states
    - Timestamps for each cycle
  - **Root cause**
    - Agent protocol (`stage-2-keyword-tdd.md`) said: "Record RED→GREEN→REFACTOR in the TDD log (**passed back to orchestrator**)"
    - This made logs the orchestrator's responsibility, but the orchestrator didn't persist them
    - The agent protocol lacked explicit file-creation instructions
  - **Fix required**
    - Update `stage-2-keyword-tdd.md` to require the agent to create log files directly
    - Each RED/GREEN cycle should write pytest output to a persistent log
    - Agent should create the Logseq page as part of its deliverables
  - **Evidence for [[H3 — Logseq Traceability]]**
    - Traceability doesn't happen automatically — agent protocols must explicitly require it
    - "Passed back to orchestrator" is a lossy handoff pattern
    - Better: agents create their own artifacts, orchestrator verifies they exist
