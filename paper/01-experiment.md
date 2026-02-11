# The Experiment

## Motivation

This experiment aimed to test pipeline methodology, not to build production software. The research questions concerned whether AI agents could be trusted to follow a rigorous software development process when constrained by formal stages, explicit contracts, and test-first discipline. The choice of an IRC server provided a well-specified problem domain (RFC 1459 and RFC 2812) with clear correctness criteria and a mix of networking, state management, and protocol parsing challenges.

## Scope

The implementation covered five core features:

1. **Connection** — Client registration (NICK, USER), welcome sequence (001-004 replies)
2. **Channels** — Creation, joining (JOIN), leaving (PART), listing (LIST)
3. **Messaging** — Channel messages (PRIVMSG to channels), direct messages (PRIVMSG to users)
4. **Keepalive** — PING/PONG mechanism to detect dead connections
5. **Disconnection** — Graceful shutdown (QUIT), error handling (ERROR), cleanup

The scope deliberately excluded TLS/SSL, authentication mechanisms (NickServ, ChanServ), DCC file transfers, server-to-server linking, channel operators, and channel modes beyond basic operation. The implementation supported a subset of RFC 1459/2812 sufficient to demonstrate multi-client chat functionality.

## Hypotheses

The experiment tested three hypotheses:

**H1 — Idiomatic Odin**: Can agentic architecture produce good code in an unfamiliar language? Specifically, would agents produce memory-safe, correctly-structured Odin without prior training on Odin-specific patterns?

**H2 — Pipeline Trust**: Can a full BDD→TDD pipeline be trustable to AI agents? Would the six-stage methodology (Keyword TDD, Architecture, Contract, Implementation, Integration, Retrospective) converge reliably to correct implementations without human debugging?

**H3 — Logseq Traceability**: Can agents produce meaningful knowledge graphs? Would autonomous generation of interconnected logs in Logseq format create a navigable audit trail of architectural decisions, bug fixes, and learning?

## Constraints

**Language**: Odin was chosen as a deliberately unfamiliar language. Neither Claude Opus nor Claude Sonnet had extensive training data on Odin idioms, forcing the system to learn from documentation and compiler feedback rather than pattern-matching from training.

**Environment**: Single machine, single week, no external dependencies beyond the Odin compiler and Python test framework. All agent invocations used Claude Code (Opus 4.6 for orchestration, Sonnet 4.5 for implementation).

**Human Role**: The human operator (QA engineer at Active International) acted as orchestrator-of-orchestrators: validating pipeline adherence, logging interventions, and performing diagnosis when agents reached diagnostic dead-ends. The human did not write implementation code.

## Timeline

The experiment ran over seven calendar days:

- Day 1: Pipeline design, first feature (Connection) in waterfall mode, discovery that iterative-per-feature beats waterfall
- Days 2-3: Channels and Messaging features, emergence of string lifetime bug pattern
- Day 4: Pre-feature string lifetime audit, Keepalive feature with zero bugs
- Day 5-6: Disconnection feature (most complex, 830K tokens), ordering bug discovery
- Day 7: Critical crash fix (map key double-free), final integration validation

Total effort: approximately 50 agent invocations, 50 git commits, 15 human interventions, 3.2 million tokens across all stages.
