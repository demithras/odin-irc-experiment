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

Every agent MUST create TWO persistent files in `pages/` (Logseq format):
- **Detail log page**: `pages/Log — S<N> <Stage>: <Feature>.md` (verbatim output, cycle-by-cycle, in Logseq outline format)
- **Summary page**: `pages/Stage <N> — <Stage>: <Feature>.md` (summary, links, properties)

Both files MUST use Logseq outline format:
- Root bullet with title, tags, and properties
- All content as indented bullets (2-space indent per level)
- `[[wiki links]]` for cross-references
- Relevant tags (#tdd/cycle, #arch/decision, #contract/clause, #integration/scenario)

Do NOT return logs as ephemeral text — create files directly.
Do NOT place files in `logs/` — ALL pages go in `pages/`.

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

## Race Condition Prevention

### Map Key Cleanup Pattern
When removing a map entry and freeing the key string, ALWAYS:
```
delete_key(&map, key)   // FIRST: remove entry (hashes/compares key internally)
delete(key)             // THEN: free the key string
```
NEVER `delete(key)` before `delete_key()` — `delete_key` reads the key during hash lookup. If freed, another thread can reuse that memory → comparison reads garbage → dangling entry → heap corruption. See [[irc-udf]], [[irc-slw]].

### Mutex Discipline
- Hold `clients_mutex` for the entire collect + format + send operation (no pointer escape after unlock)
- Never return `^Client` pointers from mutex-protected lookups unless caller holds the mutex
- Broadcast to peers BEFORE removing from channels (peers collected from channel.members)

### Stress Testing
- 5x loop minimum for concurrency validation (single-run passes are unreliable)
- ASAN/TSAN may mask timing-dependent bugs by changing allocation patterns
- LLDB + `malloc_error_break` for Heisenbugs that sanitizers mask

## Sandbox Constraints

- Integration tests need `dangerouslyDisableSandbox: true` for network binding
- HEREDOC syntax doesn't work in sandbox — use simple `-m` strings for git commits
