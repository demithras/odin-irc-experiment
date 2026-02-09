- **String Lifetime Audit** #audit
  status:: completed
  date:: 2026-02-09
  bead:: [[irc-5cl]]
  agent:: sonnet-4.5
  scope:: Full `src/` codebase (8 files)
  - **Scope**: Full `src/` directory — 8 files audited
    - [[client.odin]], [[server.odin]], [[channel.odin]], [[handlers.odin]], [[message.odin]], [[replies.odin]], [[validation.odin]], [[main.odin]]
  - **Findings**
    - 1 critical bug found and fixed via TDD
    - 2 latent issues documented and fixed proactively
    - 5 areas already correct (prior features handled correctly)
  - **Fixed Bugs**
    - **Bug 1**: `client.channels` map keys not cloned in `client_join_channel` — channel names from `message.params[0]` became dangling pointers after `message_destroy`. Fixed with `strings.clone()` on store, `delete()` in `client_leave_channel` and `client_destroy`.
  - **Latent Issues** (safe now, fragile for future)
    - **Latent 1**: `client.hostname` not cloned in `client_create` — safe because called with literal "localhost", but fragile if hostname becomes dynamic.
    - **Latent 2**: `server.host` not cloned in `server_create` — safe because called with literal "0.0.0.0", but fragile if host becomes configurable.
  - **Already Correct**
    - `client.nickname`, `client.username`, `client.realname` — cloned in setters, freed in destructor ✅
    - `server.nicknames` map keys — cloned in `server_register_nickname`, freed in `server_destroy` ✅
    - `server.channels` map keys — cloned in `handle_join`, freed in `server_destroy` and `handle_part` ✅ (fixed in [[irc-qo0]])
    - `channel.name` — cloned in `channel_create`, freed in `channel_destroy` ✅
    - `Message` struct fields — transient by design (valid only until `message_destroy`) ✅
  - **Methodology**: Strict TDD
    - For each bug: RED test (expose bug) → GREEN fix (`strings.clone()` + `delete()`) → VERIFY (all tests pass, no leaks)
    - Test names: `test_client_hostname_survives_buffer_overwrite`, `test_client_channels_map_keys_survive_message_destroy`, `test_server_host_string_lifetime`
  - **Test Results**
    - All 54 Odin unit tests pass ✅
    - 0 memory leaks ✅
    - Binary builds successfully ✅
  - **Evidence for [[H1 — Idiomatic Odin]]**
    - Agent-written code ALREADY handled string lifetime correctly in 5/6 areas
    - The ONE bug was in a stub function filled later (blindspot in refactor phase, not initial development)
    - Latent issues were safe by default (agent chose literals, not dynamic strings)
    - **Observation**: Agent is MORE careful during active feature development than when filling stubs or refactoring. Full codebase audits catch dormant issues before they become bugs.
    - **Verdict**: MIXED → GOOD WITH CAVEATS (agent writes correct code when focused, but stubs create blindspots)
  - **Evidence for [[H2 — Pipeline Trust]]**
    - [[Stage 7 — Retrospective: Messaging]] recommended "full codebase audit before next feature"
    - Audit found 1 real bug + 2 latent issues BEFORE [[Keepalive]] development
    - Pipeline's self-correcting mechanism worked: retro identified gap → audit applied fix proactively
    - **Verdict**: Evidence supports H2 (pipeline catches its own gaps)
  - **Evidence for [[H3 — Logseq Traceability]]**
    - Audit log structured for Logseq (markdown, wikilinks, properties)
    - Links to: [[Pipeline Overview]], [[Human Decisions]], future feature pages
    - **Verdict**: Evidence supports H3 (traceability scales to meta-activities like audits)
  - **Next Steps**
    - Update [[Pipeline Overview]] to note audit completion
    - Proceed with [[irc-b9h]] (Keepalive) or address P1 beads first
    - Consider adding string lifetime checklist to [[Stage 5 — Implementation]] agent protocol
  - **Detail Log**: [[Log — String Lifetime Audit]]
