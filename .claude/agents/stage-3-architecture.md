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

## CRITICAL CONSTRAINT: Skeleton Only

You MUST produce skeleton code with proc signatures and TODO comments.
You MUST NOT implement proc bodies.

### Allowed
```odin
handle_join :: proc(server: ^Server, client: ^Client, message: ^Message) {
    // TODO: Validate channel name
    // TODO: Create channel if doesn't exist
    // TODO: Add client to channel members
    // TODO: Send JOIN echo to all members
    // TODO: Send NAMES list to joiner
}
```

### FORBIDDEN
```odin
handle_join :: proc(server: ^Server, client: ^Client, message: ^Message) {
    if !validate_channel_name(message.params[0]) {  // ❌ NO IMPLEMENTATION
        send_err_nosuchchannel(server, client, message.params[0])
        return
    }
    // ... (full implementation)
}
```

### Why This Matters
Stage 5 (Implementation) drives implementation through TDD. If you implement in Stage 3, Stage 5 becomes a rubber stamp that only verifies pre-existing code. This violates the RED→GREEN→REFACTOR cycle.

### Verification
Stage 4 (Contract) agent should verify proc bodies contain only TODO comments, not implementations.

## Persistent Logging — REQUIRED

You MUST create these files (do NOT defer to the orchestrator):

### 1. Detail log page: `pages/Log — S3 Architecture: <Feature>.md`
Use Logseq outline format (root bullet with properties, all content as indented bullets with `[[wiki links]]`).
For each architectural decision, log:
```
- **Log — S3 Architecture: <Feature>** #log/detail #stage/3
  type:: log
  status:: complete
  stage:: 3
  feature:: [[<Feature>]]
  summary-page:: [[Stage 3 — Architecture: <Feature>]]
  - **Decision N**: <title> #arch/decision
    - **Context**: Why was this decision needed?
    - **Options considered**: What alternatives existed?
    - **Chosen**: What was picked and why?
    - **Odin reference**: `src/<file>.odin::<struct or proc>`
    - **Test reference**: What test expectation drove this?
```
Do NOT place files in `logs/` — ALL pages go in `pages/`.

### 2. Logseq page: `pages/Stage 3 — Architecture: <Feature>.md`
- Status, agent, hypothesis, input/output properties
- Summary of structs and procs created
- Links to `[[Log — S3 Architecture: <Feature>]]` for decision details
- Compilation verification result
- Follow the Logseq outliner format used in existing `pages/Stage *.md` files

### 3. Verify artifacts exist before completing

## Concurrency Design — REQUIRED for Shared-State Features

When designing procs that access shared state (maps, channels, client lists), annotate skeleton TODOs with mutex discipline:

```odin
handle_example :: proc(server: ^Server, client: ^Client, message: ^Message) {
    // TODO: Lock clients_mutex
    // TODO: Access server.channels (UNDER LOCK)
    // TODO: Format message (UNDER LOCK — no pointer escape)
    // TODO: Send to peers (UNDER LOCK — peers may be freed after unlock)
    // TODO: Unlock clients_mutex
    // NOTE: Do NOT return ^Client pointers from locked sections
}
```

**Key principles for TODO annotations**:
1. Mark which operations need mutex protection
2. Note where lock is acquired and released
3. Flag any pointer that could escape the lock scope
4. Note operation ordering constraints (e.g., "broadcast BEFORE channel removal")

**Map key cleanup pattern** (reference in TODOs):
```
// TODO: Find key, delete_key FIRST, THEN delete(key)
// (delete_key hashes/compares keys — key must be valid during call)
```

## Odin Conventions

- `core:net` for TCP, `core:thread` for concurrency, `core:sync` for mutexes
- Data-oriented design, no OOP
- Explicit allocators where relevant
- `@(test)` attribute for tests in same file
- Proc stubs: `proc_name :: proc(...) -> ... { }`
