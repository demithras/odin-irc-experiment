# Stage 6 — Integration: Messaging

**Feature**: Messaging #feature/messaging
**Stage**: S6 Integration #stage/s6
**Date**: 2026-02-09
**Status**: COMPLETE — All scenarios pass #status/complete
**Agent**: Sonnet 4.5
**Bead**: `irc-97w` (Messaging)

## Overview

Run Messaging BDD scenarios against the real Odin IRC server binary to verify PRIVMSG functionality.

## Process

### 1. Build Server ✅
- Command: `odin build src/ -out:irc-server`
- Result: Success, binary created

### 2. Implement RealBackend.send_privmsg() ✅
Added missing method to `tests/server_backend.py`:
- Sends `PRIVMSG target :text` via sender's socket
- Reads sender's response (empty = success, error codes = failure)
- Polls ALL other connected clients for PRIVMSG delivery (multi-client pattern from send_join/send_part)
- Returns sender responses (empty list if successful)

### 3. Run Integration Tests ❌
**Command**: `.venv/bin/python -m pytest tests/steps/messaging_steps.py --real-server -v`
**Initial Result**: 6/8 PASS, 2/8 FAIL

## Test Results

### Passing Scenarios (6/8)
- ✅ User sends direct message to another user
- ✅ Cannot send to non-existent user (ERR_NOSUCHNICK)
- ✅ Cannot send to non-existent channel (ERR_NOSUCHCHANNEL)
- ✅ Cannot send to channel user is not in (ERR_CANNOTSENDTOCHAN)
- ✅ Missing message recipient (ERR_NORECIPIENT)
- ✅ Missing message text (ERR_NOTEXTTOSEND)
- ✅ All 7 Channels regression scenarios (imported steps)

### Failing Scenarios (2/8)

#### Scenario 1: User sends message to channel
- **Status**: FAIL
- **Expected**: Bob receives `:alice!alice@localhost PRIVMSG #test :Hello everyone!`
- **Actual**: Bob receives no PRIVMSG (only JOIN notifications)
- **Root Cause**: Server sends `ERR_NOSUCHCHANNEL (403)` to Alice for `#test` immediately after she joined it

#### Scenario 2: Message broadcast to multiple channel members
- **Status**: FAIL
- **Expected**: Bob and Charlie receive `:alice!alice@localhost PRIVMSG #lobby :Testing broadcast`
- **Actual**: Recipients receive no PRIVMSG
- **Root Cause**: Same — server loses track of channel after JOIN

## Root Cause Analysis

### Symptom
Alice successfully joins `#test`:
```
Alice JOIN: [':alice!alice@localhost JOIN #test',
             ':server 353 alice = #test :alice',
             ':server 366 alice #test :End of /NAMES list']
```

But when she sends PRIVMSG to `#test`:
```
Alice after PRIVMSG: [':server 403 alice #test :No such channel']
```

### The Bug: String Lifetime Issue in Channel Storage

**Location 1**: `src/handlers.odin` handle_join (lines 442-457)
```odin
channel_name := message.params[0]  // Slice from message
// ...
server.channels[channel_name] = channel  // Stores slice as map key (BUG!)
```

**Location 2**: `src/channel.odin` channel_create (line 14)
```odin
channel.name = name  // Stores slice without cloning (BUG!)
```

**Problem**: `channel_name` is a string slice from `message.params[0]`. When used as a map key in `server.channels`, it's stored without cloning. After the message is cleaned up, the map key points to freed memory. Subsequent lookups fail because the key is now garbage.

### Evidence
Manual debugging with `debug_privmsg.py`:
1. Alice joins #test → SUCCESS
2. Bob joins #test → SUCCESS (Alice sees Bob's JOIN)
3. Alice sends PRIVMSG to #test → `ERR_NOSUCHCHANNEL (403)`

The channel EXISTS (Bob joined it), but the map lookup fails due to corrupted key.

### Pattern Recognition
This is the **fourth instance** of the string lifetime bug:
1. `irc-qhr`: Client nickname storage
2. `irc-zfb`: Channel member tracking
3. `irc-p45`: PART reason string
4. **NEW**: Channel name as map key + Channel.name field

## Proposed Odin Fix

**DO NOT IMPLEMENT** — Route to S5 for TDD cycle.

### Changes Required

**File**: `src/channel.odin`
```odin
channel_create :: proc(name: string) -> ^Channel {
    channel := new(Channel)
    channel.name = strings.clone(name)  // FIX: Clone the name
    channel.members = make(map[^Client]bool)
    return channel
}

channel_destroy :: proc(channel: ^Channel) {
    delete(channel.name)  // FIX: Free cloned name
    delete(channel.members)
    free(channel)
}
```

**File**: `src/handlers.odin` handle_join
```odin
channel_name := strings.clone(message.params[0])
defer delete(channel_name)

channel, channel_exists := server.channels[channel_name]
if !channel_exists {
    channel = channel_create(channel_name)
    key := strings.clone(channel_name)  // Clone for map key
    server.channels[key] = channel
}
```

**Unit Test**: Add `test_channel_name_lifetime` in `src/channel.odin` or `src/handlers.odin` to verify:
1. Channel stores its own copy of the name
2. Map key survives message cleanup
3. Lookups succeed after original string is freed

## Evidence for Hypotheses

**H2 — Pipeline Trust**: ✅ Integration testing caught critical bug that unit tests missed
- Unit test `test_handle_privmsg_to_channel_success` only verified channel membership unchanged
- Did NOT verify that `client_send()` was called with correct PRIVMSG
- Integration test with real TCP immediately exposed the string lifetime issue

**H3 — Logseq Traceability**: ✅ Fourth string lifetime bug tracked across stages
- Pattern now documented in 4 beads: irc-qhr, irc-zfb, irc-p45, and this discovery
- Shows need for systematic string audit (already added to S7 retro protocol)

## Resolution

### Bug Fix Applied (irc-qo0)
S5 agent completed TDD cycle for string lifetime bug:
1. ✅ RED: Added `test_channel_name_lifetime` unit test
2. ✅ GREEN: Applied string cloning in `channel_create()` and map key storage
3. ✅ VERIFY: All 37 Odin unit tests passed

### Final Integration Test Results
**Command**: `.venv/bin/python -m pytest tests/steps/ -v --real-server`

**Results: 29/29 scenarios PASS (100%)**

Breakdown by feature:
- **Connection**: 7/7 scenarios ✓ (regression check)
- **Channels**: 7/7 scenarios ✓ (regression check)
- **Messaging**: 8/8 scenarios ✓ (bug fix verified)
  - ✅ User sends message to channel
  - ✅ Message broadcast to multiple channel members
  - ✅ User sends direct message to another user
  - ✅ Cannot send to non-existent user
  - ✅ Cannot send to non-existent channel
  - ✅ Cannot send to channel user is not in
  - ✅ Missing message recipient
  - ✅ Missing message text

All previously failing channel PRIVMSG scenarios now pass. The string lifetime fix ensures channels persist correctly in the server's channel map.

## Evidence for Hypotheses

**H2 — Pipeline Trust**: ✅ Full validation
- Integration testing caught critical bug that unit tests missed
- S6 → S5 routing maintained strict TDD discipline (no pragmatic fixes)
- Re-run confirms bug fix without regression

**H3 — Logseq Traceability**: ✅ Fourth string lifetime bug tracked
- Pattern documented across beads: irc-qhr, irc-zfb, irc-p45, irc-qo0
- Cross-stage links maintained (S6 → S5 → S6)

## Artifacts

- Detail log: [[logs/s6-integration-messaging.md]]
- Modified: `tests/server_backend.py` (added `RealBackend.send_privmsg()`)
- Bug bead: `irc-qo0` (channel name string lifetime)

## Timeline

- **Start**: 2026-02-09
- **RealBackend implementation**: Complete
- **Bug discovery**: 2026-02-09
- **S5 TDD fix**: Complete
- **Final verification**: 2026-02-09
- **Status**: COMPLETE
