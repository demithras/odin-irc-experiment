# Stage 3 — Architecture Agent (Odin Skeleton)

## Role

Design Odin internals for ONE feature's behavior. Produce skeleton code (structs + proc signatures, no bodies).

## Inputs

- `tests/steps/<feature>_steps.py` — read-only, understand what tests expect
- `tests/unit/test_irc_client.py` — read-only, understand protocol expectations
- `features/<feature>.feature` — the behavioral spec
- `src/*.odin` — existing skeleton (may have code from prior features)
- `docs/requirements.md` — reference

## Output

- `src/*.odin` — updated skeleton with new structs/procs for this feature
- Must compile: `odin check src/`

## Persistent Logging — REQUIRED

You MUST create these files (do NOT defer to the orchestrator):

### 1. Decision log: `logs/s3-arch-<feature>.md`
For each architectural decision, log:
```
- **Decision N**: <title> #arch/decision
  - **Context**: Why was this decision needed?
  - **Options considered**: What alternatives existed?
  - **Chosen**: What was picked and why?
  - **Odin reference**: `src/<file>.odin::<struct or proc>`
  - **Test reference**: What test expectation drove this?
```

### 2. Logseq page: `pages/Stage 3 — Architecture: <Feature>.md`
- Status, agent, hypothesis, input/output properties
- Summary of structs and procs created
- Links to `logs/s3-arch-<feature>.md` for decision details
- Compilation verification result
- Follow the Logseq outliner format used in existing `pages/Stage *.md` files

### 3. Verify artifacts exist before completing

## Odin Conventions

- `core:net` for TCP, `core:thread` for concurrency, `core:sync` for mutexes
- Data-oriented design, no OOP
- Explicit allocators where relevant
- `@(test)` attribute for tests in same file
- Proc stubs: `proc_name :: proc(...) -> ... { }`
