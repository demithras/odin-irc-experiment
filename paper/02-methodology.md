# The Pipeline

## Pipeline Architecture

The pipeline comprised six stages executed iteratively per feature:

```
S2: Keyword TDD     →  Python step definitions, mock backend, unit tests
         ↓
S3: Architecture    →  Odin skeleton (structs, proc signatures, NO bodies)
         ↓
S4: Contract        →  Protocol agreement (Python expectations ↔ Odin types)
         ↓
S5: Implementation  →  Fill proc bodies via strict RED→GREEN→REFACTOR TDD
         ↓
S6: Integration     →  BDD scenarios against real compiled server (READ-ONLY)
         ↓
S7: Retrospective   →  Extract improvements, update protocols
```

Each feature cycled through all six stages before proceeding to the next feature. This iterative approach emerged after Day 1, when an initial waterfall attempt (all S2, then all S3, etc.) proved brittle.

## Stage Descriptions

**S2 — Keyword TDD**: A Python-specialized agent wrote pytest-bdd step definitions and a mock IRC server backend. The mock server provided fast, deterministic responses for unit testing Gherkin scenarios without requiring a compiled Odin binary. This stage tested the tests themselves: could the agent write correct step definitions that would later work against the real server?

**S3 — Architecture**: An architecture-specialized agent designed the Odin module structure, defined structs for state management, and declared procedure signatures with precise type annotations. Critically, S3 produced only skeletons: no procedure bodies, no implementation logic. This constraint prevented premature implementation and forced explicit contract negotiation in S4.

**S4 — Contract**: A contract-specialized agent reconciled Python test expectations with Odin implementation capabilities. This stage resolved type mismatches, clarified protocol semantics (e.g., when to send numeric replies vs. command responses), and documented assumptions. S4 was the heaviest cross-referencer, reading both Python step definitions and Odin type signatures.

**S5 — Implementation**: An implementation-specialized agent filled procedure bodies using strict TDD. For each test failure, the agent wrote minimal code to make that specific test pass, then refactored. S5 agents received only the contract document and Odin test output; they never read Python tests, ensuring implementation was driven by contract, not by reverse-engineering test internals.

**S6 — Integration**: An integration-specialized agent ran BDD scenarios against the compiled Odin server. S6 had a critical constraint: READ-ONLY access to Odin source. When integration tests failed, S6 diagnosed the root cause and reported it to the orchestrator, who then routed bug fixes back to S5 for proper TDD cycles. This prevented "pragmatic fixes" that would erode pipeline trust.

**S7 — Retrospective**: A retrospective-specialized agent analyzed the completed feature cycle, extracted patterns (e.g., "string lifetime bugs recurred three times"), and updated agent protocols (e.g., "S5 must clone all returned strings"). S7 produced both a feature summary and process improvements for subsequent features.

## Key Design Decisions

**ServerBackend Abstraction**: The Python test infrastructure used a pluggable backend. MockBackend provided instant responses for unit tests. RealBackend spawned the compiled Odin server for integration tests. This separation enabled fast iteration in S2/S5 while preserving end-to-end validation in S6.

**Iterative Per-Feature**: After discovering that waterfall mode (complete all S2 stages, then all S3 stages) created brittle dependencies, the pipeline shifted to iterative: each feature completed all six stages before starting the next. This allowed earlier features to inform later ones and reduced coordination overhead.

**Strict TDD Enforcement**: Agents defaulted to writing tests and implementation simultaneously. Human intervention enforced RED (write failing test) → GREEN (minimal passing code) → REFACTOR (clean up). This discipline proved essential for H2 validation.

**S6 Never Fixes Odin**: When integration tests revealed bugs in the Odin server, S6 agents were prohibited from modifying source code. All fixes routed back to S5, where a proper TDD cycle (write failing Odin test, implement fix, verify) maintained traceability. This rule prevented diagnostic shortcuts that would compromise pipeline integrity.

**Skeleton-First S3**: Early features revealed that agents over-implemented during architecture stages, writing complete procedure bodies instead of just signatures. Enforcing skeleton-only S3 forced genuine contract negotiation in S4 and genuine TDD in S5.

## Orchestrator Model

The system used a two-tier agent architecture:

- **Orchestrator** (Claude Opus 4.6): Managed stage transitions, validated outputs, performed diagnostics when agents reached dead-ends, logged human interventions. The orchestrator never wrote implementation code.
- **Specialists** (Claude Sonnet 4.5): Executed individual stages (S2 through S7). Each specialist had stage-specific context: S5 saw contracts but not Python tests; S6 saw integration logs but could not modify Odin source.

This division prevented context overload. The orchestrator maintained the full project timeline; specialists focused on bounded tasks.

## Two-Tier Logging

Every agent produced two persistent artifacts:

1. **Detail Log**: `pages/Log — S<N> <Stage>: <Feature>.md` — Verbatim cycle-by-cycle output in Logseq outline format. For S5, this captured every RED→GREEN→REFACTOR cycle. For S6, every integration test run and diagnosis.

2. **Summary Page**: `pages/Stage <N> — <Stage>: <Feature>.md` — High-level summary with links to detail logs, tagged with Logseq attributes (e.g., `#arch/decision`, `#integration/scenario`).

Both files used Logseq's outliner format (indented bullets, wiki-links, properties). This dual structure enabled both detailed forensics (detail logs) and navigable overviews (summary pages). Early experiments with ephemeral tool output proved lossy; persistent files became mandatory for H3 validation.
