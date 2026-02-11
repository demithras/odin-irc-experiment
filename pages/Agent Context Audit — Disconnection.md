- **Agent Context Audit — Disconnection** #audit #context #session/SES-20260211-01
  type:: audit
  feature:: [[Disconnection]]
  session:: [[SES-20260211-01]]
  purpose:: Track what context each stage agent receives vs. what it actually needs
  - **S2 — Keyword TDD**
    - **Prompt includes**: Feature description (6 scenarios summarized), method signatures to build (7 methods), key test scenarios, list of existing infrastructure files, rules summary
    - **Prompt size**: ~2K chars (concise — no inline file content)
    - **Agent protocol size**: 192 lines (read by agent via `.claude/agents/stage-2-keyword-tdd.md`)
    - **Files referenced in prompt**: features/disconnection.feature, tests/mock_irc_server.py, tests/server_backend.py, tests/irc_client.py, tests/conftest.py, tests/steps/{connection,messaging,keepalive}_steps.py
    - **Files agent actually read**: agent protocol, feature file, mock_irc_server.py, server_backend.py, existing step files (connection, messaging, keepalive, channels), conftest.py, unit test files
    - **Files agent wrote**: tests/mock_irc_server.py, tests/server_backend.py, tests/unit/test_mock_irc_server.py, tests/unit/test_server_backend.py, tests/steps/disconnection_steps.py, 2x pages/ logs
    - **Token usage**: 96K tokens, 59 tool calls, ~465s
    - **Observation**: Agent read its own protocol + all referenced files. Prompt was concise (no inline content), agent self-discovered what it needed. The 192-line protocol is the heaviest context piece. Could potentially trim protocol to ~100 lines by removing examples.
  - **S3 — Architecture**
    - **Prompt includes**: Feature description (6 scenarios summarized), 4 proc signatures with TODO outlines, list of existing src files to review
    - **Prompt size**: ~1.5K chars (concise — no inline file content)
    - **Agent protocol size**: 92 lines (read by agent via `.claude/agents/stage-3-architecture.md`)
    - **Files referenced in prompt**: features/disconnection.feature, src/server.odin, src/protocol.odin, src/channel.odin, src/types.odin
    - **Files agent actually read**: agent protocol, feature file, src/handlers.odin, src/server.odin, src/channel.odin, src/replies.odin, src/types.odin, tests/steps/disconnection_steps.py
    - **Files agent wrote**: src/handlers.odin, src/server.odin, src/replies.odin, 2x pages/ logs
    - **Token usage**: 75K tokens, 26 tool calls, ~182s
    - **Observation**: Lighter than S2 — shorter protocol (92 vs 192 lines), fewer files to touch. Agent read step defs (for understanding expectations) even though protocol says "read-only". Protocol is already lean. Could possibly skip step_defs read if contract info were in prompt.
  - **S4 — Contract**
    - **Prompt includes**: Feature description, 5 proc locations for skeleton check, 6 key clauses to verify, RealBackend method list, files to read
    - **Prompt size**: ~2K chars (concise — no inline file content)
    - **Agent protocol size**: 109 lines (read by agent via `.claude/agents/stage-4-contract.md`)
    - **Files referenced in prompt**: src/handlers.odin, src/server.odin, src/replies.odin, tests/steps/disconnection_steps.py, tests/mock_irc_server.py, tests/server_backend.py, features/disconnection.feature, docs/contract.md, pages/Stage 3 — Architecture: Disconnection.md
    - **Files agent actually read**: agent protocol, S3 summary page, all 3 src files (handlers, server, replies), disconnection_steps.py, mock_irc_server.py, server_backend.py, feature file, docs/contract.md
    - **Files agent wrote**: docs/contract.md, 2x pages/ logs
    - **Token usage**: 122K tokens, 21 tool calls, ~399s
    - **Observation**: Highest token usage so far (122K) despite fewer tool calls (21). S4 reads the most files of any stage — it cross-references both Python and Odin sides. The 109-line protocol is moderate. High token count likely from large file reads (mock_irc_server.py, server_backend.py are substantial). Could reduce by providing inline summaries of Python expectations instead of having agent read full files.
  - **S5 — Implementation** (3 rounds: initial + 2 bug fixes)
    - **Round 1 (initial)**: 87K tokens, 37 tool calls, ~346s
      - Prompt: full contract summary inline, 5 proc locations, string lifetime guidance
      - Prompt size: ~2.5K chars
    - **Round 2 (bug fix 1)**: 113K tokens, 62 tool calls, ~537s
      - Prompt: S6 failure symptoms, suspected missing handler
      - Found dispatch_command return value bug + missing mutex — but didn't find root cause
    - **Round 3 (bug fix 2)**: 75K tokens, 19 tool calls, ~553s
      - Prompt: PRECISE diagnosis from orchestrator manual testing (ERROR works, broadcast doesn't)
      - Found and fixed ordering bug immediately
    - **Total S5**: 275K tokens, 118 tool calls, ~1436s (3 rounds)
    - **Agent protocol size**: 134 lines (heaviest protocol)
    - **Files referenced**: src/handlers.odin, src/server.odin, src/replies.odin, docs/contract.md, features/disconnection.feature
    - **Files agent wrote**: src/handlers.odin, src/server.odin, src/replies.odin, pages/ log (appended)
    - **Observation**: S5 was the most expensive stage — 3 rounds because:
      1. Initial implementation had ordering bug (unit tests passed but integration failed)
      2. Bug fix round 1 found secondary issues but not root cause (wrong diagnosis from S6/explore)
      3. Bug fix round 2 worked immediately because orchestrator provided precise diagnosis
      Key lesson: **precise bug diagnosis dramatically reduces fix cost** (75K vs 113K). Round 3 was 3x more efficient than round 2 despite taking longer wall-clock. The orchestrator broke protocol to get precise diagnosis — agents couldn't diagnose the ordering bug from test output alone.
  - **S6 — Integration** (3 rounds: initial + re-run + fix)
    - **Round 1 (initial)**: 58K tokens, 10 tool calls, ~242s
      - Prompt: 6 scenario descriptions, watch points
      - Result: 1/6 PASS — misdiagnosed as "QUIT handler missing"
    - **Round 2 (re-run)**: 59K tokens, 20 tool calls, ~286s
      - Prompt: bug-was-fixed context, timing hints for RealBackend
      - Result: 5/6 PASS — fixed is_connection_closed, flagged abnormal disconnect
    - **Round 3 (abnormal disconnect fix)**: 78K tokens, 39 tool calls, ~435s
      - Prompt: PRECISE diagnosis (server works, test timing wrong)
      - Result: 6/6 PASS, 62/62 regression — fixed socket.shutdown
    - **Total S6**: 195K tokens, 69 tool calls, ~963s (3 rounds)
    - **Agent protocol size**: 97 lines
    - **Observation**: S6 is the second most expensive stage (after S5). Multiple rounds needed because:
      1. Initial run gave wrong diagnosis (S6 said handler was missing — it existed)
      2. Re-run found 5/6 but couldn't fix the last one (timing issue)
      3. Final fix worked only after orchestrator manually proved server was correct
      Key pattern: **S6 agents struggle to distinguish Odin bugs from test infrastructure bugs**. When given precise "server works, test is wrong" diagnosis, fix was immediate.
  - **S7 — Retro**
    - **Prompt includes**: Full event timeline from orchestrator, context audit data, specific improvements to consider, key events breakdown
    - **Prompt size**: ~3K chars (largest prompt — rich context needed for analysis)
    - **Agent protocol size**: 101 lines
    - **Files referenced in prompt**: pages/Stage * — *: Disconnection.md, pages/Human Decisions.md, .claude/agents/*.md
    - **Files agent actually read**: agent protocol, all 6 stage summary pages, Human Decisions, all 6 agent protocols, Pipeline Overview
    - **Files agent wrote**: 2x pages/ logs, updated 3 agent protocols, updated Pipeline Overview
    - **Token usage**: 82K tokens, 25 tool calls, ~304s
    - **Observation**: S7 is the most READ-heavy stage (reads ~15 files) but moderate in tokens. It needs broad context but doesn't write much code. The rich prompt (3K) with pre-analyzed events helped agent focus on improvements rather than re-discovering issues.
  - **Summary**
    - **Total session**: ~830K tokens across 11 agent invocations (8 unique stages + 3 bug fix rounds)
    - **Pattern — universally needed context**:
      - Agent protocol file (~100-190 lines) — read by every agent
      - Feature file (features/disconnection.feature) — read by S2, S3, S4, S5
      - Project CLAUDE.md — auto-injected by Claude Code
    - **Pattern — stage-specific context**:
      - S2: needs existing test infra (mock_irc_server.py, server_backend.py, step files)
      - S3: needs Odin source (src/*.odin) + step defs for expectations
      - S4: needs BOTH sides (heaviest cross-referencing)
      - S5: needs Odin source + contract ONLY (deliberately isolated from Python tests)
      - S6: needs binary + test infra + feature file (NO Odin source)
      - S7: needs all stage logs + agent protocols (broadest read scope)
    - **Waste identified**:
      - S4 re-reads full Python test files that S2 already summarized — could use draft contract from S2 instead
      - S5 reads docs/contract.md even when contract was inline in prompt
      - S6 initial run spent tokens on wrong diagnosis — diagnostic smoke test would save 58K
    - **Recommendation — minimal context per agent**:
      - **Trim protocols**: S3 (92 lines) is already lean. S2 (192 lines) could lose examples → ~120 lines. S5 (134 lines) could conditionally include string audit section.
      - **Inline key data**: S5 benefits from inline contract (saves file read). S6 bug fix benefits from inline symptoms.
      - **S4 optimization**: Pass S2's draft contract to S4 to reduce cross-reference reads.
      - **S6 diagnostic protocol** (added by S7): Should cut re-run cost by 50% by catching test infra bugs in first pass.
      - **Cost driver**: Bug fix rounds (470K of 830K = 57%) dominate. Clean runs (S2-S4 + S5 initial + S7 = 360K) are within expectations.
