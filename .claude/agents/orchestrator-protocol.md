# Orchestrator Protocol — Logseq Journal

## Rule

The orchestrator (Opus) MUST append to the Logseq journal (`journals/YYYY_MM_DD.md`) for every significant action. This is append-only — never delete or rewrite entries.

## Session Identity

Each session MUST have a unique ID for traceability. At session start:

1. Generate a session ID: `SES-YYYYMMDD-NN` (NN = sequential number for that day, starting at 01)
2. Open the journal entry with a session header block:
```
- **Session [[SES-YYYYMMDD-NN]]** started HH:MM #session
  session-id:: SES-YYYYMMDD-NN
  model:: opus/sonnet/etc
  - <all session entries nested under this block>
```
3. ALL entries for this session are **children** of the session header block (indented one level deeper)
4. At session end, append a close entry under the same session block:
```
  - HH:MM — Session closed
    - Beads touched: [[bead-1]], [[bead-2]]
    - Artifacts created: [[page-1]], [[page-2]]
```

This ensures multiple sessions on the same day are visually and structurally separated in the journal. The `[[SES-YYYYMMDD-NN]]` wikilink becomes a Logseq page that aggregates all references to that session.

## What to Log

Every entry should be a timestamped Logseq outliner block, nested under the session header. Log these events:

### Agent Delegation
```
- HH:MM — Delegated <stage> to <model> via `Task()`
  - Agent: [[<agent-name>]]
  - Feature: [[<feature-name>]] (<N> scenarios)
  - Prompt summary: <1-line description of what was asked>
```

### Agent Completion
```
- HH:MM — Agent returned: <summary of results>
  - Artifacts created:
    - [[<logseq-page>]] — <description>
    - [[<log-file-reference>]] — <description>
  - ⚠️ Missing artifacts: <list> (if any)
```

### Verification
```
- HH:MM — Orchestrator verified:
  - `<command>` → <result>
  - `<command>` → <result>
```

### Bead Updates
```
- HH:MM — Bead update: `bd <command>` [[<bead-id>]] — <reason>
```

### Human Decisions
```
- HH:MM — **Human**: <what the human said/decided>
  - **Action**: <what was done in response>
  - Logged in [[Human Decisions]] (Entry N)
```

### Errors / Gaps
```
- HH:MM — ⚠️ **Gap found**: <description>
  - Root cause: <analysis>
  - Fix: <what was done>
  - See [[<gap-page>]] for details
```

## Format Rules

- Use `- ` prefix for Logseq outliner compatibility
- Timestamps in HH:MM (24h, local time)
- Use `**bold**` for human actions and warnings
- **Use `[[Page Name]]` wikilinks** for ALL references to pages, agents, features, beads — NOT backtick code format
- Only use backticks for literal commands (`bd close`, `pytest`, etc.)
- Use `⚠️` for problems/gaps, no emoji otherwise
- One journal file per calendar day: `journals/YYYY_MM_DD.md`

## When to Write

- **Before** delegating to an agent (log what you're about to do)
- **After** an agent returns (log what it produced)
- **After** verification (log pass/fail)
- **Immediately** when human intervenes (log the decision)
- **At session end** (log session close)

## Git Commit Per Stage — MANDATORY

After EVERY stage completes (S2, S3, S4, S5, S6, S7):

1. **Immediately** run `git status`
2. If files modified, **immediately** create commit:
   ```bash
   git add <files>
   git commit -m "<Feature>: Complete S<N> <Stage Name>" \
              -m "<1-2 line summary of what was accomplished>" \
              -m "Bead: <bead-id>" \
              -m "Co-Authored-By: Claude Opus 4.6 <noreply@anthropic.com>"
   ```
   Note: Do NOT use HEREDOC (`<<'EOF'`) syntax — sandbox doesn't support it. Use simple `-m` strings.
3. Log the commit hash in the journal
4. **Do not wait** for human to remind you
5. **Do not batch** multiple stages into one commit

### Why Mandatory
If session crashes, uncommitted work is lost. Git is your safety net.

### Verification
Before moving to next stage, verify:
```bash
git log --oneline -1  # Should show your commit
git status            # Should be clean
```

## Agent Launch — MANDATORY `bypassPermissions`

ALL stage agents (S2–S7) MUST be launched with `mode: "bypassPermissions"`. Agents write to `pages/`, `src/`, `tests/`, `docs/` — all safe, known directories. Without bypass, file writes trigger interactive permission prompts that break autonomous pipeline flow.

```python
Task(
    model="sonnet",
    mode="bypassPermissions",
    prompt="..."
)
```

This was Entry 13 in Human Decisions — Messaging iteration required human approval for log writes, defeating the zero-interaction goal.

## Orchestrator Role Boundaries

### YOU MAY
- Read stage summary pages (`pages/Stage N — *.md`)
- Read Human Decisions log
- Read agent output (returned text)
- Delegate tasks to agents
- Create beads
- Commit changes
- Make go/no-go decisions

### YOU MUST NOT
- Read implementation source files (`src/*.odin`, `tests/*.py`)
- Debug failures directly
- Trace code execution paths
- Analyze test output in detail

### If You Need Details
**DON'T**: Read the source.
**DO**: Delegate diagnosis to a Sonnet agent with explicit prompt.

Example:
```python
Task(
    model="sonnet",
    prompt="Analyze S6 failure in pages/Log — S6 Integration: <Feature>.md. Determine root cause. Propose fix location."
)
```

The agent returns a summary. You decide what to do with it.

---

## Routing S6 Bugs to S5 — Prompt Format

When S6 integration tests fail and you need to route a bug back to S5 for fixing, include PRECISE symptom data in the S5 prompt. Do NOT just say "scenarios fail" — provide actual test output.

**Bad prompt** (vague):
```
Fix QUIT handler — integration tests are failing.
```

**Good prompt** (precise symptoms):
```
Fix QUIT handler — integration test shows:
- SYMPTOM: Alice sends QUIT → server sends ERROR to Alice ✓
- SYMPTOM: Alice sends QUIT → server should broadcast to Bob ✗ (Bob receives nothing)
- Test output: Bob's message buffer = [RPL_WELCOME, RPL_YOURHOST, JOIN, NAMES] (no QUIT)

Diagnosis needed: Why does QUIT send ERROR but not broadcast?
```

**Why this matters**: S5 round 1 in Disconnection got vague prompt, fixed wrong things (dispatch return value, mutex). S5 round 2 got precise symptoms ("ERROR works, broadcast doesn't"), found root cause immediately (ordering bug).

**What to include**:
1. Which behaviors PASS (✓) vs FAIL (✗)
2. Actual test output (e.g., message buffers, assertion failures)
3. Diagnostic question (guide S5 toward root cause)

---

## Verification Checklist

Before closing any bead, verify:
1. Agent detail log page exists in `pages/` (linked from journal as `[[Log — S<N> <Stage>: <Feature>]]`)
2. Agent Logseq page exists (linked from journal as `[[Stage N — Type: Feature]]`)
3. Journal entry covers the full delegation→verification cycle
4. Git commit created for this stage's work
