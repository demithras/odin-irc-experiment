title:: S2 Refactor — ServerBackend Abstraction
type:: refactor
status:: complete
date:: 2026-02-06
feature:: Connection
hypothesis:: [[H2 — Pipeline Trust]]

- ## Summary
	- Unified S2 (mock BDD) and S6 (integration BDD) behind a single `ServerBackend` abstraction
	- Step definitions now use `server_backend` fixture — same code runs against MockBackend (fast, no network) or RealBackend (`--real-server` flag)
	- Eliminated 3 duplicate files and the "parallel worlds" problem where S2 and S6 had separate step definitions
- ## Trigger
	- Human asked: "What's the point of mocks if they use different files?"
	- Revealed that S2 step defs and S6 integration step defs were completely disconnected
	- `/meta` analysis scored **ServerBackend abstraction at 85%** — chosen approach
	- Logged in [[Human Decisions]] (Entry 8)
- ## Architecture
	- **4-layer stack** (top = closest to Gherkin):
		- Layer 4: **Step definitions** (`tests/steps/connection_steps.py`) — thin glue, uses `server_backend` fixture
		- Layer 3: **ServerBackend** (`tests/server_backend.py`) — abstract interface + MockBackend + RealBackend
		- Layer 2: **MockIRCServer** (`tests/mock_irc_server.py`) — pure Python protocol mock (used by MockBackend)
		- Layer 1: **IRCClient** (`tests/irc_client.py`) — client helper with `feed_responses()` for mock injection
	- **Fixture swap** in `tests/conftest.py`:
		- Default: `MockBackend()` — wraps MockIRCServer, no network
		- `--real-server`: `RealBackend()` — wraps real TCP to Odin binary
- ## Files Changed
	- **Created**:
		- `tests/server_backend.py` — 298 lines (ServerBackend base, MockBackend, RealBackend)
		- `tests/unit/test_server_backend.py` — 115 lines (9 unit tests, TDD'd)
		- [[Log — S2 Server Backend TDD]] — 7 TDD cycles logged
	- **Rewritten**:
		- `tests/steps/connection_steps.py` — now uses `server_backend` fixture exclusively
		- `tests/conftest.py` — added `--real-server` flag and `server_backend` fixture
	- **Deleted** (duplicates eliminated):
		- `tests/steps/connection_steps_integration.py`
		- `tests/integration/test_connection_integration.py`
		- `tests/integration/conftest.py`
	- **Updated**:
		- `.claude/agents/stage-2-keyword-tdd.md` — documents 4-layer architecture
		- `.claude/agents/stage-4-contract.md` — includes ServerBackend verification
		- `.claude/agents/stage-6-integration.md` — no longer writes step defs, just runs `--real-server`
- ## RealBackend Integration Fix
	- First integration run hung indefinitely — `receive_message()` had no socket timeout
	- Added `socket.settimeout(1.0)` — caused `OSError: cannot read from timed out object` (Python's `makefile()` buffer permanently corrupted after timeout)
	- Switched to `select.select()` + `makefile().readline()` — `select` and `makefile` buffer are unaware of each other; `readline` consumed all socket data into Python buffer, making `select` report "not ready"
	- **Final fix**: `select.select()` + raw `socket.recv()` with manual line buffer — bypasses `makefile()` entirely in RealBackend read path
	- Lesson: never mix `socket.makefile()` with `socket.settimeout()` or assume `select()` reflects `makefile()` buffer state
- ## Test Results
	- 33 unit tests passing (10 IRCClient + 14 MockIRCServer + 9 ServerBackend)
	- 7 BDD scenarios passing via MockBackend (0.04s)
	- 7 BDD scenarios passing via RealBackend with `--real-server` (4.83s)
	- Total: **40 tests, both backends green**
- ## H2 Evidence
	- **POSITIVE**: Architectural flaw caught during human review, fixed via systematic `/meta` analysis
	- **Design pattern**: Ports-and-Adapters / Hexagonal — Gherkin scenarios are the port, backends are swappable adapters
	- **Key lesson**: If S2 and S6 don't share step definitions, the mock layer provides no value chain guarantee
- ## Links
	- Previous refactor: [[S2 Refactor — MockServer Extraction]]
	- TDD log: [[Log — S2 Server Backend TDD]]
	- Decision log: [[Human Decisions]] (Entry 8)
