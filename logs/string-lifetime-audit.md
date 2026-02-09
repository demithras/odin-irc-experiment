# String Lifetime Audit — Full Codebase
- **Date**: 2026-02-09
- **Bead**: [[irc-5cl]]
- **Scope**: All `src/` files (8 files total)
- **Agent**: Sonnet 4.5
- **Session**: Manual audit + TDD fixes

## Methodology
- Audited every struct with string fields
- Audited every map with string keys
- Audited every string assignment that persists beyond current scope
- Applied strict TDD for every bug found (RED test → GREEN fix → verify)
- All fixes followed pattern: `strings.clone()` on store, `delete()` in destructor

## Findings

### Finding 1: `client.hostname` not cloned
- **File**: `src/client.odin:33` (client_create)
- **Severity**: LATENT (safe now, fragile for future)
- **Root cause**: Direct assignment `client.hostname = hostname` without cloning. Currently safe because only called with literal "localhost" in server_handle_client, but if hostname becomes dynamic (e.g., reverse DNS lookup), the source string could be freed or reused.
- **Test**: `test_client_hostname_survives_buffer_overwrite` (client.odin:245)
- **Fix**: Clone hostname on assignment (`strings.clone(hostname)`), free in `client_destroy` (`delete(client.hostname)`)

### Finding 2: `client.channels` map keys not cloned (CRITICAL BUG)
- **File**: `src/client.odin:189` (client_join_channel)
- **Severity**: BUG
- **Root cause**: `client.channels[channel] = true` stores channel string directly without cloning. The `channel` parameter comes from `message.params[0]` via `handle_join`. When the message is destroyed via `message_destroy`, the params dynamic array is freed, leaving the map key as a dangling pointer. Any subsequent access to the map (iteration, lookup, etc.) reads freed memory.
- **Test**: `test_client_channels_map_keys_survive_message_destroy` (client.odin:255)
- **Fix**:
  - Clone channel name in `client_join_channel` (`strings.clone(channel)`)
  - Free cloned keys in `client_leave_channel` (find key, delete before delete_key)
  - Free all cloned keys in `client_destroy` (iterate keys, delete each)

### Finding 3: `server.host` not cloned
- **File**: `src/server.odin:33` (server_create)
- **Severity**: LATENT (safe now, fragile for future)
- **Root cause**: Direct assignment `server.host = host` without cloning. Currently safe because only called with literal "0.0.0.0" in main.odin, but if host becomes configurable (e.g., from command line or config file), the source string could be freed or reused.
- **Test**: `test_server_host_string_lifetime` (server.odin:520)
- **Fix**: Clone host on assignment (`strings.clone(host)`), free in `server_destroy` (`delete(server.host)`)

## Already Correct

### `client.nickname`, `client.username`, `client.realname`
- **Status**: ✅ CORRECT
- Already cloned in `client_set_nickname` and `client_set_userinfo` (client.odin:51, 92-93)
- Already freed in `client_destroy` (client.odin:41-43)
- Tests exist: `test_client_nickname_survives_message_destroy`, `test_client_userinfo_survives_message_destroy`

### `server.nicknames` map keys
- **Status**: ✅ CORRECT
- Already cloned in `server_register_nickname` (server.odin:201)
- Already freed in `server_destroy` (server.odin:53-55)
- Test exists: `test_server_register_nickname_string_lifetime` (server.odin:281)

### `server.channels` map keys
- **Status**: ✅ CORRECT
- Already cloned in `handle_join` (handlers.odin:460)
- Already freed in `server_destroy` and `handle_part` (server.odin:59-62, handlers.odin:541-545)
- Fixed in prior feature (irc-qo0 bug)

### `channel.name` field
- **Status**: ✅ CORRECT
- Already cloned in `channel_create` (channel.odin:15)
- Already freed in `channel_destroy` (channel.odin:22)
- Test exists: `test_channel_name_string_lifetime` (channel.odin:118)

### `Message` struct fields
- **Status**: ✅ CORRECT (by design)
- All Message fields (`prefix`, `command`, `params`, `trailing`) are transient — they point into the parsed buffer and are only valid until `message_destroy` is called
- This is intentional: messages are parsed, processed, and destroyed quickly
- All code that stores message data beyond the message lifetime MUST clone (e.g., `client_set_nickname`, `server_register_nickname`, `client_join_channel`)

## Summary
- Files audited: 8 (`client.odin`, `server.odin`, `channel.odin`, `handlers.odin`, `message.odin`, `replies.odin`, `validation.odin`, `main.odin`)
- Bugs found: 1 (client.channels map keys)
- Bugs fixed: 1 via TDD
- Latent issues documented: 2 (client.hostname, server.host) — fixed proactively
- Already correct: 5 areas (client user fields, server.nicknames, server.channels, channel.name, Message transient fields)
- All tests pass: ✅ YES — 54 tests, 0 failures, 0 memory leaks
- Binary builds: ✅ YES — `odin build src/` successful

## Test Output
```
odin test src/
Finished 54 tests in 2.211ms. All tests were successful.
```

## Evidence for Hypotheses

### H1 — Idiomatic Odin
**Observation**: The agent-written code ALREADY handled string lifetime correctly in most places (5/6 areas). The agent understood Odin's string-as-slice semantics and applied `strings.clone()` consistently when storing strings from transient sources (message params).

**Blindspot**: The ONE bug (client.channels map keys) was in a "stub" function (`client_join_channel` was marked as stub during Connection feature, filled in during Channels feature without full lifetime analysis). This suggests the agent is MORE careful during active feature development than when filling stubs.

**Latent issues**: The two latent issues (client.hostname, server.host) were SAFE because the agent chose safe defaults (literals). The agent's defensive instinct was correct, but not explicitly encoded (no cloning). Audit caught these before they became bugs.

**Verdict**: MIXED → GOOD WITH CAVEATS. Agent writes correct code when focused, but stubs and refactors create blindspots. Full codebase audits are necessary before new features to catch dormant issues.

### H2 — Pipeline Trust
This audit validates the Messaging S7 retro recommendation: "Full codebase audit before next feature." The pipeline caught a real bug (client.channels) and two latent issues BEFORE Keepalive development. This is evidence that the pipeline's self-correcting mechanisms work.

**Verdict**: Evidence supports H2. Pipeline identified its own gaps and applied fixes proactively.

### H3 — Logseq Traceability
This audit will be linked from:
- `pages/Pipeline Overview.md` (audit completed before Keepalive)
- `pages/Stage 5 — Implementation: Keepalive.md` (if Keepalive proceeds)
- `pages/Human Decisions.md` (if human intervenes)

The audit log itself is structured for Logseq consumption (markdown, wikilinks, properties).

**Verdict**: Evidence supports H3. Traceability infrastructure scales to meta-activities (audits, retros, process improvements).

## Next Steps
1. Create Logseq page `pages/String Lifetime Audit.md`
2. Update `pages/Pipeline Overview.md` to note audit completion
3. Proceed with Keepalive feature (`irc-b9h`) or address P1 beads first
4. Consider adding string lifetime checklist to S5 agent protocol
