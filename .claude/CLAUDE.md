# IRC Server Project — Claude Code Instructions

## Project Overview

Building an IRC server in Odin using a BDD→TDD pipeline with iterative per-feature development.

## Language & Tooling

- **Odin**: `dev-2026-02:b942f72cb` via Homebrew
- **Python**: 3.9.6 (not 3.11+) with `.venv/` for pytest-bdd tests
- **Git**: Per-stage commits required (see orchestrator protocol)

## S6 Integration Rules

The Stage 6 (Integration) agent tests BDD scenarios against the real Odin server binary. This stage has strict boundaries:

### Read-Only for Odin Source
- **Integration stage does NOT modify `src/` files** — no exceptions
- Integration tests may reveal bugs in Odin implementation
- When Odin bugs are found in S6:
  1. Agent reports the failure with root cause analysis
  2. Agent proposes the Odin fix (describe what proc needs what change)
  3. Orchestrator creates a bug bead and routes to S5 for proper TDD cycle

### No Pragmatic Fixes
S6 **never** applies Odin fixes directly. All Odin bugs go back to S5 for strict TDD (RED test → GREEN fix → verify). This is non-negotiable. Pragmatic fixes erode pipeline trust (see Human Decisions Entry 10, 12).

## Pipeline Stages (Per Feature)

- S2: Keyword TDD (Python step definitions, mock tests)
- S3: Architecture (Odin skeleton, design decisions)
- S4: Contract (protocol agreement between Python tests and Odin)
- S5: Implementation (fill Odin proc bodies, strict TDD)
- S6: Integration (BDD scenarios vs real server)
- S7: Retrospective (extract improvements, update protocols)

## Traceability Requirements

Every agent MUST create persistent files:
- Detail log: `logs/s<N>-<stage>-<feature>.md` (verbatim output, cycle-by-cycle)
- Logseq page: `pages/Stage <N> — <Stage>: <Feature>.md` (summary, links, properties)

Do NOT return logs as ephemeral text — create files directly.

## Git Workflow

Orchestrator creates one commit per stage with format:
```
<Feature>: Complete S<N> <Stage Name>

<1-2 line summary>

Bead: <bead-id>
Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>
```

Use `-m` flags for multi-line messages (not HEREDOC — sandbox limitation).

## Hypothesis Tracking

This project tests 3 hypotheses:
- **H1 — Idiomatic Odin**: Agentic architecture → good code in unfamiliar language
- **H2 — Pipeline Trust**: Full BDD→TDD pipeline → trustable to AI agents
- **H3 — Logseq Traceability**: Agents → meaningful Logseq traceability graph

Evidence is logged in stage pages and updated in `pages/Pipeline Overview.md`.

## Human Decisions Log

All human interventions are logged in `pages/Human Decisions.md` (append-only). This captures:
- Course corrections
- Process changes
- Bug fixes applied outside normal workflow
- Evidence for hypothesis evaluation

## Testing Commands

- Odin unit tests: `odin test src/`
- Odin build: `odin build src/ -out:irc-server`
- Python unit tests: `.venv/bin/python -m pytest tests/unit/ -v`
- Python integration tests: `.venv/bin/python -m pytest tests/integration/ -v` (requires `dangerouslyDisableSandbox: true`)

## Sandbox Constraints

- Integration tests need `dangerouslyDisableSandbox: true` for network binding
- HEREDOC syntax doesn't work in sandbox — use simple `-m` strings for git commits
