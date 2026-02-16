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
  - **Entry 7** — S2 Redesign: Extract MockServer, Don't Meta-Test #decision/architecture
    stage:: 2
    date:: 2026-02-06
    - **Found**: Step definitions in `connection_steps.py` contain ~150 lines of mock orchestration logic (conditional branching, state tracking with `_nick_sent`/`_user_sent`, protocol simulation). This logic was never TDD'd — only `IRCClient` helper was tested.
    - **Human proposal**: "Meta-tests" — tests that test step definition functions directly (tests that test tests)
    - **Analysis** (`/meta` CLEAR framework): Four options scored. Meta-tests (45%) create "turtles all the way down" paradox. Extracting logic into testable `MockIRCServer` class (82%) is the standard fix for "too much logic in glue code".
    - **Decision**: Option B — Extract `MockIRCServer` class from step definitions, TDD it, keep step definitions as thin glue (~5 lines each)
    - **S2 protocol updated**: Agent now produces 3 TDD artifacts: `MockIRCServer` (TDD'd), `IRCClient` (TDD'd), thin step definitions (no logic)
    - **Action**: Refactor existing Connection tests retroactively to validate approach
    - **Evidence for [[H2 — Pipeline Trust]]**: First full iteration revealed architectural flaw in test structure. Retro analysis (human + `/meta`) improved the protocol before second iteration.
  - **Entry 8** — Unify S2 and S6: ServerBackend Abstraction #decision/architecture
    stage:: 2, 4, 6
    date:: 2026-02-06
    - **Found**: S2 and S6 produce completely separate step definition files for the same Gherkin feature. Mock step defs don't carry over to integration. Changes to one don't propagate. Two parallel worlds.
    - **Human insight**: "What's the point of mocks and tests for mocks if they use different files?"
    - **Analysis** (`/meta` CLEAR framework): Four options scored. ServerBackend abstraction (85%) unifies step definitions behind swappable backend. S2 thinner (78%) drops mock BDD runs entirely. Keep duplicates (30%) is unmaintainable at scale.
    - **Decision**: Option A — Create `ServerBackend` interface with `MockBackend` and `RealBackend`. One set of step definitions per feature. Fixture swap via `--real-server` flag.
    - **Impact on pipeline**:
      - S2: TDD MockIRCServer + MockBackend + IRCClient. Write ONE set of step definitions.
      - S4: Define ServerBackend interface methods for the feature.
      - S6: Implement RealBackend. Run SAME steps with `--real-server`. Zero new step code.
    - **Evidence for [[H2 — Pipeline Trust]]**: Second architectural flaw found in test structure before starting second feature. Pipeline self-corrects when human asks "why?"
  - **Entry 9** — S3 Wrote Full Implementations, Not Skeletons #decision/process
    stage:: 3, 5
    date:: 2026-02-06
    - **Found**: Channels S3 agent wrote full handle_join/handle_part implementations instead of skeleton stubs. S3 protocol says "Produce skeleton code (structs + proc signatures, no bodies)" but agent went beyond.
    - **Options**:
      1. Revert S3 code to skeletons, let S5 implement from scratch
      2. Continue as-is, observe how S5 handles pre-implemented code
      3. Update S3 protocol with hard enforcement rule
    - **Decision**: Option 2 — continue and observe. This is a natural experiment for H2.
    - **Future action**: Update S3 agent protocol with explicit "skeleton only" hard rule for next feature
    - **Watch**: Does S5 still add value via TDD? Or does it become a rubber stamp?
    - **Evidence for [[H2 — Pipeline Trust]]**: Agent protocols need explicit constraints — "no bodies" must be enforced, not assumed
  - **Entry 10** — S6 Bug Routed Back to S5 (Not Pragmatic Fix) #decision/process
    stage:: 5, 6
    date:: 2026-02-06
    - **Found**: S6 integration caught string lifetime bug — `client_set_nickname` assigns without `strings.clone()`, nickname becomes dangling pointer after `message_destroy()`
    - **S6 agent proposed**: Pragmatic fix (apply + unit test in S6, acknowledge TDD violation)
    - **Human decision**: Reject pragmatic fix. Create a beads bug, route back to S5 for proper TDD cycle (RED: write test that reproduces the bug → GREEN: fix with strings.clone → verify)
    - **Rationale**: The whole point of the pipeline is strict TDD. Connection S6 used a pragmatic fix (Entry in CLAUDE.md) and we noted it as a violation. This time, do it right.
    - **Evidence for [[H2 — Pipeline Trust]]**: Human enforces pipeline discipline. Pragmatic shortcuts erode trust.
  - **Entry 11** — Context Window Overflow + Orchestrator Role Violation #decision/architecture
    stage:: all
    date:: 2026-02-06
    - **Found (1)**: Channels feature consumed entire context window — autocompacted during S6 investigation. 6 stages + bug detour + verification passes exceeded context budget.
    - **Found (2)**: After autocompact, orchestrator (Opus) started debugging S6 failure directly — reading `handlers.odin`, `server.odin`, `message.odin`, tracing code paths. This is agent work, not orchestrator work.
    - **Decision**: Create two P1 beads:
      - [[irc-tn1]] Sprint planning — define context-window-sized work units per feature
      - [[irc-1p1]] Orchestrator context reduction — agents self-verify, orchestrator gets summaries only
    - **Immediate action**: Delegate remaining S6 failure to Sonnet agent (not orchestrator debug)
    - **Evidence for [[H2 — Pipeline Trust]]**: Pipeline must fit within tooling constraints. Context window is a hard limit, like memory. Sprint boundaries = memory management for agents.
  - **Entry 12** — S6 Always Routes to S5: No Pragmatic Fixes #decision/process
    stage:: 5, 6
    date:: 2026-02-06
    - **Found**: S6 found second Odin bug (multi-message TCP parsing — only first message per recv processed). Agent recommended pragmatic fix.
    - **Human decision**: Route to S5. **Make this the default.** Remove pragmatic fix option entirely from S6 protocol and CLAUDE.md.
    - **Rationale**: Two S6 bugs in a row both routed to S5. The pattern is clear — S6 should never fix Odin code. Codify the pattern, don't decide case-by-case.
    - **Impact**: Updated `.claude/agents/stage-6-integration.md` (removed Pragmatic Fix Protocol section). Updated `.claude/CLAUDE.md` (replaced pragmatic fix with "no exceptions" rule).
    - **Bug bead**: [[irc-zfb]] (P1) — blocks [[irc-q9d]] (S6 Integration)
    - **Evidence for [[H2 — Pipeline Trust]]**: Pipeline discipline hardens through repeated enforcement. Rules should match actual practice, not theoretical flexibility.
  - **Entry 13** — Agent File Write Permissions Break Autonomous Flow #decision/process
    stage:: all
    date:: 2026-02-09
    - **Found**: During Messaging iteration, agents writing log files (`logs/`, `pages/`) triggered permission prompts requiring human approval. This broke the goal of zero human interaction.
    - **Root cause**: Only S6 agents were launched with `mode: "bypassPermissions"` (for network access). S2-S5 and S7 agents used default permission mode, which prompts for file writes.
    - **Decision**: All pipeline stage agents should use `mode: "bypassPermissions"` since they write to known, safe directories (`logs/`, `pages/`, `src/`, `tests/`, `docs/`).
    - **Impact**: Update orchestrator protocol to mandate `bypassPermissions` for all stage agents.
    - **Evidence for [[H2 — Pipeline Trust]]**: Autonomous pipeline requires autonomous agents. Permission prompts are friction that undermines trust in the pipeline's ability to run unattended.
  - **Entry 14** — Logs Migration: `logs/` Eliminated, All Pages in Logseq Format #decision/architecture
    stage:: all
    date:: 2026-02-09
    - **Found**: 20 detail log files in `logs/` directory were invisible to Logseq (not in `pages/`, not in outline format). Broken `[[logs/...]]` wiki links across summary pages and journals. Half of project traceability data outside the knowledge graph.
    - **Root cause**: Original CLAUDE.md design separated "detail logs" (plain markdown in `logs/`) from "Logseq pages" (outline format in `pages/`). Agents followed this two-tier convention exactly as instructed.
    - **Decision**: Eliminate `logs/` directory entirely. All artifacts go to `pages/` in Logseq outline format. Detail logs use naming convention `Log — S<N> <Stage>: <Feature>.md`.
    - **Impact**: Migrated 20 files (7,162 lines) to Logseq format in `pages/`. Updated 8 agent protocol files. Fixed 20+ broken wiki links across journals and summary pages. Deleted `logs/` directory.
    - **Evidence for [[H3 — Logseq Traceability]]**: Traceability requires ALL artifacts in the graph. A two-tier system with half the data outside Logseq undermines the hypothesis. Now 100% of project artifacts are graph-visible.
  - **Entry 15** — bypassPermissions Broken: Prompts on Every Stage Agent #decision/process
    stage:: all (S2-S7)
    date:: 2026-02-10
    - **Found**: ALL Keepalive stage agents (S2-S7) triggered file write permission prompts despite being launched with `mode: "bypassPermissions"`. Human had to approve multiple times per agent, across every stage — not just S2 as initially recorded. Dozens of manual approvals total.
    - **Root cause**: Unknown — `bypassPermissions` was correctly set in every `Task()` call, same as mandated in Entry 13. The Messaging session (SES-20260209-01) had the same issue (Entry 13), which we believed was fixed by mandating bypassPermissions. It was not fixed — the mode parameter does not prevent permission prompts for file operations in subagents. May be a Claude Code platform limitation where `bypassPermissions` applies to Bash commands but not to Edit/Write tool calls.
    - **Workaround**: Human selected "Yes, allow all edits during this session (shift+tab)" repeatedly. This session-wide grant persists but must be re-granted each session.
    - **Impact**: Significant friction — defeats the goal of zero human interaction during pipeline execution. Each approval interrupts agent flow and requires human attention.
    - **Evidence for [[H2 — Pipeline Trust]]**: Pipeline is trustworthy in terms of correctness (zero bugs), but not yet autonomous due to platform-level permission friction. `bypassPermissions` mode does not deliver on its promise for file write operations. This is a Claude Code platform constraint, not a pipeline design issue.
  - **Entry 16** — S6 Orchestrator Direct Fix: Nickname Key Free Ordering #decision/process
    stage:: 6
    date:: 2026-02-12
    bead:: [[irc-slw]]
    - **Found**: S6 stress test crashed with SIGABRT. Root cause: pre-existing `delete(key)` before `delete_key()` bug in nickname map cleanup — same class as [[irc-udf]] but in 3 different locations missed by the original fix.
    - **Human decision**: Apply fix directly (orchestrator) instead of routing to S5 for TDD cycle.
    - **Rationale**: Fix is a trivial 2-line pattern swap matching the validated irc-udf pattern. Pre-existing bug, not introduced by S5 race fixes. Full S5 TDD for this would be pure ceremony.
    - **Deviation from Entry 12 rule**: Entry 12 says "S6 never fixes Odin code." This is an exception because: (a) the fix pattern is already validated by irc-udf, (b) it's a mechanical pattern swap not a design change, (c) creating a bead → S5 → S6 cycle for 3 lines would cost ~80K tokens for zero insight.
    - **Evidence for [[H2 — Pipeline Trust]]**: Rules should serve the pipeline, not the other way around. When a fix is trivially correct and the pattern is validated, enforcing full TDD ceremony wastes resources without improving quality.
