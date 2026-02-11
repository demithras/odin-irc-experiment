# odin-irc-experiment

An IRC server written in Odin, built entirely through a BDD→TDD AI agent pipeline as a research experiment.

**Quick Stats**: 3,300 lines of Odin | 70 Odin tests | 68 Python unit tests | 63 BDD scenarios | 5 features | 50 commits | ~3.2M tokens

## Overview

This project implements a functional IRC server supporting core RFC 1459/2812 commands. The server handles multiple concurrent clients, channel management, and private messaging. Built as a research experiment to validate whether AI agents can produce trustworthy, idiomatic code in an unfamiliar language through a rigorous BDD→TDD pipeline.

Supported commands: `NICK`, `USER`, `JOIN`, `PART`, `PRIVMSG`, `QUIT`, `PING`, `PONG`

The server listens on port 6667 and can be tested with any standard IRC client (`nc`, `telnet`, or GUI clients).

## Architecture

The codebase consists of 8 Odin modules totaling 3,300 lines:

| Module | Lines | Responsibility |
|--------|-------|---------------|
| main.odin | 14 | Entry point |
| server.odin | 849 | TCP listener, client management, threading |
| client.odin | 300 | Client state, send/receive, buffering |
| handlers.odin | 1223 | IRC command dispatch (NICK, USER, JOIN, PART, PRIVMSG, QUIT, PING/PONG) |
| channel.odin | 135 | Channel state and membership |
| message.odin | 140 | IRC message parsing (RFC 1459) |
| validation.odin | 150 | Nickname/channel validation (RFC 2812) |
| replies.odin | 489 | Numeric reply formatting (001, 353, 432, etc.) |

## Building & Running

### Prerequisites

- Odin compiler (`dev-2026-02:b942f72cb` or later)
- Python 3.9+ (for tests)
- Make

### Commands

```bash
# Build the server
make build

# Run the server (listens on :6667)
make run

# Connect with netcat
nc localhost 6667
```

Example IRC session:
```
NICK alice
USER alice 0 * :Alice Smith
JOIN #test
PRIVMSG #test :Hello world
QUIT :Goodbye
```

## Testing

Three test tiers validate correctness at different levels:

```bash
# Setup Python test environment (first time only)
make setup

# Run Odin unit tests (70 tests)
make test-odin

# Run Python unit tests with mock backend (68 tests)
make test-unit

# Run BDD integration tests against real server (63 scenarios)
make test-bdd

# Run all tests
make test
```

The BDD scenarios in `features/` define expected behavior in Gherkin format. Integration tests compile and run the real server binary, exercising end-to-end functionality.

## The AI Pipeline

This project was built using a 6-stage AI agent pipeline, executed iteratively for each feature:

- **S2 (Keyword TDD)**: Python step definitions with mock IRC backend
- **S3 (Architecture)**: Odin skeleton design (structs and proc signatures)
- **S4 (Contract)**: Protocol agreement between Python tests and Odin implementation
- **S5 (Implementation)**: Fill Odin proc bodies via strict TDD (RED→GREEN→REFACTOR)
- **S6 (Integration)**: BDD scenarios against compiled server binary
- **S7 (Retrospective)**: Extract improvements and update protocols

Orchestrator: Claude Opus 4.6. Implementers: Claude Sonnet 4.5 agents.

See `paper/` for the full technical report analyzing the experiment's outcomes, including hypothesis validation and lessons learned about AI-driven development.

## Project Structure

```
src/                    # Odin source (8 modules, 3,300 lines)
tests/
  unit/                 # Python unit tests (68 tests)
  steps/                # Shared step definitions (mock + real backend)
  integration/          # Integration test conftest
  mock_irc_server.py    # Mock IRC server for unit tests
  server_backend.py     # ServerBackend abstraction (Mock vs Real)
  irc_client.py         # IRC client helper
  conftest.py           # Pytest fixtures
features/               # Gherkin feature files (5 features, 34 scenarios)
docs/                   # Contract documents
pages/                  # Logseq knowledge graph (stage logs, decisions)
journals/               # Logseq daily journals
paper/                  # Research paper (6 parts)
Makefile                # Build and test commands
```

## Research Findings

This project tested three hypotheses:

- **H1 (Idiomatic Odin)**: Positive with constraints. Agents produced good code but required proactive audits for language-specific pitfalls.
- **H2 (Pipeline Trust)**: Validated for correctness. The pipeline converged to 100% passing tests but agents struggled with autonomous diagnosis of integration failures.
- **H3 (Logseq Traceability)**: Positive. Agents produced meaningful traceability graphs linking decisions, tests, and implementations.

Key insight: Bug diagnosis (45% of total token budget) was the primary cost driver, not implementation.

## Paper

See `paper/` for the full technical report covering:
- Research design and hypotheses
- Pipeline architecture and agent protocols
- Feature-by-feature implementation narrative
- Token cost analysis and optimization insights
- Lessons learned and future directions

## License

MIT
