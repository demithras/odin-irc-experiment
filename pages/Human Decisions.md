- **Human Decisions Log** #log/human #pipeline
  purpose:: Append-only record of every human intervention, decision, and course correction during the pipeline
  - **Entry 1** — Stage 0 Checkpoint #decision/scope
    stage:: 0
    date:: 2026-02-05
    - Approved requirements as-is
    - All 5 open questions accepted with agent defaults (DMs included, no TOPIC, server name "localhost", no server-initiated PING, silently drop malformed messages)
  - **Entry 2** — Stage 1 Checkpoint: Gherkin Bug Fix #decision/fix
    stage:: 1
    date:: 2026-02-05
    - **Found**: "Duplicate USER command rejected" scenario had `And "eve" should receive RPL_WELCOME` after `When` steps — Gherkin `And` inherits `When`, making this an assertion-as-action
    - **Fixed**: Replaced inline registration with `Given a registered client "eve"` composite step
    - **Impact**: Prevented step definition mismatch in Stage 2
    - **Evidence for [[H2 — Pipeline Trust]]**: Human checkpoint caught real authoring error
  - **Entry 3** — Stage 2 Killed: Not Strict TDD #decision/process
    stage:: 2
    date:: 2026-02-05
    - **Found**: Stage 2 agent was writing all tests + implementation in one pass (waterfall TDD, not strict red→green→refactor)
    - **Decision**: Killed agent, wiped output, will relaunch with stricter TDD protocol
    - **Evidence for [[H2 — Pipeline Trust]]**: Pipeline process matters, not just output correctness
  - **Entry 4** — Pipeline Restructured: Waterfall → Iterative #decision/architecture
    stage:: all
    date:: 2026-02-05
    - **Found**: Pipeline was waterfall (all features through all stages together)
    - **Decision**: Switch to iterative per-feature approach
      - Each feature (connection, channels, messaging, keepalive, disconnection) gets its own bead
      - Each bead has sub-tasks for Stages 2–6
      - Features go through full pipeline one at a time
    - **Decision**: Agent prompts moved to `.claude/agents/*.md` for transparency
    - **Decision**: This log file (`Human Decisions.md`) created for intervention tracking
    - **Evidence for [[H3 — Logseq Traceability]]**: Traceability requires logging the interesting events (human corrections), not just happy paths
  - **Entry 5** — Memory Architecture: Logs = Memory #decision/architecture
    stage:: all
    date:: 2026-02-05
    - **Insight**: MEMORY.md and Logseq pages were duplicating information
    - **Decision**: MEMORY.md symlinked to `pages/Session Memory.md` — Logseq is the graph, MEMORY.md is the index into it
    - **Decision**: `/clear-check` improvement deferred to after S7 retro (`irc-a2x`)
    - **Decision**: `/pipeline` skill deferred to after S7 retro (`irc-50l`)
    - **Decision**: Both skills will be GLOBAL (not project-local)
    - **Rationale**: Let real experience (first full iteration) inform the skill design, not speculation
    - **Evidence for [[H3 — Logseq Traceability]]**: Single source of truth > multiple synced copies
  - **Entry 6** — S2 Traceability Gap: Agent Didn't Create Logs #decision/process
    stage:: 2
    date:: 2026-02-05
    - **Found**: S2 agent completed TDD cycles but created no persistent log files
    - **Impact**: Exact RED failure tracebacks and GREEN diffs lost — reconstructed from summary only
    - **Root cause**: Agent protocol said "passed back to orchestrator" — lossy handoff
    - **Decision**: Agent protocol must be updated to require file creation directly
    - **Decision**: Orchestrator must verify log artifacts exist before closing beads
    - **See**: [[Stage 2 — Traceability Gap]]
    - **Evidence for [[H3 — Logseq Traceability]]**: Traceability requires explicit artifact creation, not implicit handoffs
