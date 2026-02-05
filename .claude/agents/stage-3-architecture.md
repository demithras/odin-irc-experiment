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
- Logseq entries for architectural decisions

## Odin Conventions

- `core:net` for TCP, `core:thread` for concurrency, `core:sync` for mutexes
- Data-oriented design, no OOP
- Explicit allocators where relevant
- `@(test)` attribute for tests in same file
- Proc stubs: `proc_name :: proc(...) -> ... { }`
