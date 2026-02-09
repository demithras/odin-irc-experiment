title:: Retro — S2 Redesign Session
type:: retro
status:: complete
date:: 2026-02-06
session:: [[SES-20260206-02]]
feature:: Connection (infrastructure)

- ## Context
	- Session SES-20260206-02 redesigned S2 twice:
		- Refactor 1: [[S2 Refactor — MockServer Extraction]] — extract MockIRCServer, TDD it, thin step defs
		- Refactor 2: [[S2 Refactor — ServerBackend Abstraction]] — unify S2/S6 behind swappable backend
	- Then validated against real Odin server — 3 bug iterations in RealBackend before 7/7 pass
- ## 5 Insights
	- ### 1. Human's wrong idea led to right discovery
		- Human proposed "meta-tests" (tests that test step definitions) — scored 45% in `/meta`
		- The impulse was correct: untested logic existed. The fix was extraction, not meta-testing.
		- **Lesson**: "Need to test infrastructure" = smell. Logic is in the wrong layer. Extract it.
	- ### 2. Mock value chain was broken from day one (MOST CRITICAL)
		- S2 wrote mock step definitions. S6 wrote separate integration step definitions. Two parallel worlds.
		- Changes to one didn't propagate. Mock could pass while real server failed for different reasons.
		- **Not caught by S7 Retro** — retro reviewed logs and found process issues (TDD violations, missing logs)
		- **Caught by human** asking "what's the point of mocks if they use different files?"
		- **Lesson**: Retros catch process issues. Humans catch architecture issues. Both needed.
	- ### 3. `socket.makefile()` is a trap
		- 3 failed approaches: no timeout (hang), `settimeout` (buffer corruption), `select` (buffer mismatch)
		- Fix: raw `socket.recv()` + manual line buffer — bypass `makefile()` entirely
		- **Lesson**: Python `makefile()` only works for simple sequential protocols. Non-blocking = raw recv.
	- ### 4. Agent TDD log quality varies
		- MockServer log: 243 lines, 12 cycles, full verbatim pytest output — excellent
		- ServerBackend log: 94 lines, 7 cycles, summary-only — weaker traceability
		- Same model (Sonnet), similar prompts. Quality variance suggests format spec isn't tight enough.
		- **Lesson**: Protocol must specify output format so precisely there's only one interpretation.
	- ### 5. RealBackend fix bypassed TDD
		- `_read_responses()` fixed 3 times by direct edit + run against real server. No unit tests written.
		- Testing `select()` + `socket.recv()` in unit tests is genuinely hard (needs mock socket or TCP pair)
		- **Lesson**: Integration-level debugging naturally pulls you out of TDD. Log the violation.
- ## Hypothesis Evidence
	- **H1 — Idiomatic Odin**: Neutral (no Odin code changed)
	- **H2 — Pipeline Trust**: MIXED — two architectural flaws caught and fixed between iterations, but by human review, not by the pipeline itself. S7 retro missed structural issues.
	- **H3 — Logseq Traceability**: POSITIVE — 8 Human Decisions entries, 2 Logseq pages, 2 TDD logs, all cross-linked. Refactor history fully reconstructable from graph.
- ## Watch Items for Channels
	- Does S6 really work with zero new step code? (just `--real-server` flag)
	- Does `_read_responses()` handle channel-specific multi-line responses? (JOIN, PART, TOPIC may need `stop_codes` tuning)
- ## Persisted Learnings (2)
	- S7 Retro catches process issues, humans catch architecture issues
	- Python `socket.makefile()` + non-blocking = broken → use raw `socket.recv()`
- ## Links
	- Decision log: [[Human Decisions]] (Entries 7-8)
	- TDD logs: [[Log — S2 Keyword TDD: Connection Refactor]], [[Log — S2 Server Backend TDD]]
	- Journal: [[SES-20260206-02]] in `journals/2026_02_06.md`
