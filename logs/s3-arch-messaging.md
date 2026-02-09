# Stage 3 — Architecture: Messaging (PRIVMSG)

Agent: Claude Sonnet 4.5
Status: Complete
Feature: `features/messaging.feature`
Input: BDD scenarios, existing Odin codebase

---

## Overview

Designing skeleton code for PRIVMSG functionality. This enables private messaging to both channels and individual users.

---

## Architectural Decisions

### Decision 1: Placement of PRIVMSG Handler #arch/decision
- **Context**: Need to add `handle_privmsg` proc. Current handlers (NICK, USER, JOIN, PART) are in `handlers.odin`.
- **Options considered**:
  - Create new file `messaging.odin` (separation of concerns)
  - Add to existing `handlers.odin` (all handlers in one place)
- **Chosen**: Add to `handlers.odin` — consistent with existing pattern. All command handlers are centralized here.
- **Odin reference**: `src/handlers.odin::handle_privmsg`
- **Test reference**: All 8 scenarios in `features/messaging.feature`

### Decision 2: Target Discrimination (Channel vs User) #arch/decision
- **Context**: PRIVMSG can target either a channel (#name) or a user (nickname). Need to distinguish between them.
- **Options considered**:
  - Check first character of target — if '#', it's a channel
  - Look up in both maps and see which exists
  - Create dedicated type enum
- **Chosen**: Check first character — simple, fast, matches IRC convention. Channel names MUST start with '#' per validation.odin.
- **Odin reference**: `src/handlers.odin::handle_privmsg` — target discrimination logic
- **Test reference**:
  - Scenarios 1-2 (channel targets start with #)
  - Scenario 3 (user targets are nicknames)

### Decision 3: User Lookup Helper #arch/decision
- **Context**: Need to find a client by nickname for user-to-user PRIVMSG. Server has `nicknames: map[string]^Client` but no lookup helper.
- **Options considered**:
  - Add `server_find_client_by_nickname(server, nickname) -> (^Client, bool)` to `server.odin`
  - Inline map lookup in `handle_privmsg`
- **Chosen**: Add helper proc to `server.odin` — cleaner, reusable, symmetric with `server_register_nickname`.
- **Odin reference**: `src/server.odin::server_find_client_by_nickname`
- **Test reference**: Scenario 3 (direct messages), Scenario 4 (ERR_NOSUCHNICK)

### Decision 4: Channel Membership Verification #arch/decision
- **Context**: Users can only send to channels they are members of (Scenario 6).
- **Options considered**:
  - Check `client.channels` map for channel name
  - Check `channel.members` map for client pointer
- **Chosen**: Check `channel.members` — source of truth is the channel's member list. Client's channel list could be out of sync.
- **Odin reference**: `src/handlers.odin::handle_privmsg` — channel membership check
- **Test reference**: Scenario 6 (ERR_CANNOTSENDTOCHAN)

### Decision 5: Message Relay Format #arch/decision
- **Context**: PRIVMSG is relayed with sender's prefix. Need consistent format.
- **Options considered**:
  - Use `message_format()` with manually constructed Message struct
  - Direct string formatting with `fmt.aprintf`
- **Chosen**: Use `message_format()` — consistent with JOIN/PART handlers (lines 190-199, 236-249 in handlers.odin). Ensures proper IRC protocol formatting.
- **Odin reference**: `src/handlers.odin::handle_privmsg` — message relay construction
- **Test reference**:
  - Scenario 1: ":alice!alice@localhost PRIVMSG #test :Hello everyone!"
  - Scenario 3: ":alice!alice@localhost PRIVMSG bob :Hi Bob, private message"

### Decision 6: Error Reply Functions #arch/decision
- **Context**: Need 5 new error reply procs for PRIVMSG errors.
- **Options considered**:
  - Add all to `replies.odin` (centralized)
  - Create `messaging_replies.odin` (feature-specific)
- **Chosen**: Add to `replies.odin` — consistent with existing error replies (ERR_NOSUCHCHANNEL already exists from Channels feature).
- **Odin reference**: `src/replies.odin::send_err_*`
- **Test reference**: Scenarios 4-8 (error conditions)

### Decision 7: No Echo to Sender #arch/decision
- **Context**: Sender should NOT receive their own PRIVMSG (Scenarios 1-3 verify "should not receive a PRIVMSG echo").
- **Options considered**:
  - Channel: Use `server_broadcast_to_channel(... exclude: client)` — existing pattern from JOIN/PART
  - User: Simply don't send to sender (they're not the target)
- **Chosen**: Use existing exclude mechanism for channels, no special handling for user messages (sender ≠ target).
- **Odin reference**: `src/handlers.odin::handle_privmsg` — broadcast/relay calls
- **Test reference**: All scenarios verify no echo

---

## Skeleton Procs Added

### In `src/handlers.odin`:
- `handle_privmsg(server: ^Server, client: ^Client, message: ^Message)` — main PRIVMSG handler with TODO stubs

### In `src/server.odin`:
- `server_find_client_by_nickname(server: ^Server, nickname: string) -> (^Client, bool)` — lookup helper with TODO stub

### In `src/replies.odin`:
- `send_err_nosuchnick(server: ^Server, client: ^Client, nickname: string)` — 401 error
- `send_err_cannotsendtochan(server: ^Server, client: ^Client, channel: string)` — 404 error
- `send_err_norecipient(server: ^Server, client: ^Client, command: string)` — 411 error
- `send_err_notexttosend(server: ^Server, client: ^Client)` — 412 error
- `send_privmsg(server: ^Server, sender: ^Client, target: string, text: string)` — PRIVMSG relay helper (optional, if useful for S5)

**Note**: `send_err_nosuchchannel` (403) already exists from Channels feature — no duplication needed.

---

## Command Dispatch

Updated `dispatch_command` in `handlers.odin` to wire `handle_privmsg` into the switch statement for "PRIVMSG" command. Already has stub at line 280 — will replace stub with full skeleton.

---

## Verification Plan

1. `odin check src/` — must compile without errors
2. `odin test src/` — existing 37 tests must still pass
3. Visual inspection — all proc bodies contain ONLY TODO comments, no implementations

---

## Next Stage

Stage 4 (Contract) will verify skeleton completeness and document the protocol agreement between Python BDD tests and Odin implementation.
