# IRC Protocol Contract — Connection Feature

**Version**: 1.0
**Feature**: Client Connection and Registration
**Stage**: 4 (Contract Agreement)
**Generated**: 2026-02-05

This document defines the binding agreement between Python BDD tests and Odin implementation for the Connection feature. Each clause specifies exact byte sequences, behaviors, state changes, and error conditions.

---

## Contract Clauses

### NICK — Set/Change Nickname

- **Input bytes**: `NICK <nickname>\r\n`
  - Example: `NICK alice\r\n`
  - Example (empty): `NICK \r\n`
  - Example (invalid): `NICK 123invalid\r\n`
  - Example (spaces): `NICK nick with spaces\r\n`
  - Example (too long): `NICK verylongnickname123\r\n` (18 chars, limit is 16)

- **Behavior**:
  - Server parses NICK command and extracts nickname parameter
  - Server validates nickname using rules:
    - Must not be empty
    - Must be ≤16 characters
    - Must not start with a digit
    - Must not contain spaces
  - If nickname already registered by another client → ERR_NICKNAMEINUSE
  - If nickname invalid → ERR_ERRONEUSNICKNAME
  - If nickname empty → ERR_NONICKNAMEGIVEN
  - If valid and unique:
    - Store nickname in client state
    - Update client registration state to HaveNick (or Registered if USER already received)
    - Register nickname in server's nickname map
    - If USER was already sent → trigger registration sequence

- **Output (success — no registration yet)**:
  - No immediate response sent
  - Client state changes to HaveNick (RegistrationState enum)
  - Nickname stored in server's nickname registry

- **Output (success — registration complete)**:
  - Sent when both NICK and USER have been received (either order)
  - Format: Four numeric replies in sequence:
    1. `:server 001 <nickname> :Welcome\r\n`
    2. `:server 002 <nickname> :Your host\r\n`
    3. `:server 003 <nickname> :Created\r\n`
    4. `:server 004 <nickname> :Server info\r\n`
  - Client state changes to Registered

- **Output (error — empty nickname)**:
  - Format: `:server 431 * :No nickname given\r\n`
  - Uses `*` as target since client has no nickname yet
  - State: No change, remains Unregistered (or HaveUser if USER was sent)

- **Output (error — invalid format)**:
  - Format: `:server 432 * <nickname> :Erroneous nickname\r\n`
  - Examples:
    - `:server 432 * 123invalid :Erroneous nickname\r\n`
    - `:server 432 * nick with spaces :Erroneous nickname\r\n`
    - `:server 432 * verylongnickname123 :Erroneous nickname\r\n`
  - Uses `*` as target since client has no valid nickname
  - State: No change

- **Output (error — nickname in use)**:
  - Format: `:server 433 * <nickname> :Nickname is already in use\r\n`
  - Example: `:server 433 * alice :Nickname is already in use\r\n`
  - Uses `*` as target since client doesn't have this nickname
  - State: No change

- **State changes**:
  - Success path:
    - `client.registration`: Unregistered → HaveNick (or → Registered if USER already sent)
    - `client.nickname`: empty → validated nickname
    - `server.nicknames[nickname]`: nil → ^Client pointer
  - Error path: No state changes

- **Test ref**:
  - `features/connection.feature`:
    - Lines 11-16: Successful NICK→USER registration
    - Lines 20-25: Successful USER→NICK registration
    - Lines 30-31: Nickname already in use (ERR_NICKNAMEINUSE)
    - Lines 35-40: Invalid nickname formats (ERR_ERRONEUSNICKNAME)
    - Lines 44-45: Empty nickname (ERR_NONICKNAMEGIVEN)
  - `tests/steps/connection_steps.py`:
    - Lines 91-145: send_nick step implementation
    - Lines 109-114: Error condition checks
  - `tests/irc_client.py`:
    - Lines 27-33: send_nick format (NICK command with CRLF)
  - `tests/unit/test_irc_client.py`:
    - Lines 28-36: NICK command format validation

- **Skeleton ref**:
  - `src/handlers.odin`:
    - Lines 3-7: `handle_nick` proc signature
  - `src/validation.odin`:
    - Lines 3-15: `validate_nickname` proc + MAX_NICKNAME_LENGTH constant
  - `src/replies.odin`:
    - Lines 9-11: ERR_NONICKNAMEGIVEN, ERR_ERRONEUSNICKNAME, ERR_NICKNAMEINUSE constants
    - Lines 41-52: Error reply send functions
  - `src/server.odin`:
    - Lines 44-48: `server_register_nickname` proc
  - `src/client.odin`:
    - Lines 7-12: RegistrationState enum
    - Lines 36-40: `client_set_nickname` proc

- **Edge cases**:
  - **NICK sent twice before USER**: Second NICK overwrites first (if valid and unique)
  - **NICK sent after registration**: Client attempts nickname change (not implemented in Connection feature, would need separate validation)
  - **Case sensitivity**: Nicknames are case-sensitive (alice ≠ Alice)
  - **Unicode/special chars**: Test only validates ASCII; contract assumes ASCII-safe validation
  - **Concurrent NICK attempts**: Server mutex on nicknames map prevents race conditions

---

### USER — Set User Information and Complete Registration

- **Input bytes**: `USER <username> <mode> <unused> :<realname>\r\n`
  - Example: `USER alice 0 * :Alice Smith\r\n`
  - Example (incomplete): `USER frank\r\n` (missing parameters)
  - **Critical format rule**: Realname MUST be prefixed with `:` (trailing parameter)

- **Behavior**:
  - Server parses USER command and extracts four parameters:
    - `username`: User identifier (e.g., "alice")
    - `mode`: User mode flags (typically "0", unused in this implementation)
    - `unused`: Placeholder parameter (typically "*", unused)
    - `realname`: Human-readable name (trailing parameter after `:`)
  - Server validates parameter count (must be ≥4 including trailing)
  - If client already registered → ERR_ALREADYREGISTRED
  - If insufficient parameters → ERR_NEEDMOREPARAMS
  - If valid:
    - Store username and realname in client state
    - Update client registration state to HaveUser (or Registered if NICK already received)
    - If NICK was already sent → trigger registration sequence

- **Output (success — no registration yet)**:
  - No immediate response sent
  - Client state changes to HaveUser (RegistrationState enum)
  - Username and realname stored in client struct

- **Output (success — registration complete)**:
  - Sent when both NICK and USER have been received (either order)
  - Format: Four numeric replies in sequence:
    1. `:server 001 <nickname> :Welcome\r\n`
    2. `:server 002 <nickname> :Your host\r\n`
    3. `:server 003 <nickname> :Created\r\n`
    4. `:server 004 <nickname> :Server info\r\n`
  - Uses nickname (not username) as target in replies
  - Client state changes to Registered

- **Output (error — already registered)**:
  - Format: `:server 462 <nickname> :You may not reregister\r\n`
  - Example: `:server 462 eve :You may not reregister\r\n`
  - Uses client's current nickname as target
  - State: No change, remains Registered

- **Output (error — missing parameters)**:
  - Format: `:server 461 * USER :Not enough parameters\r\n`
  - Example when client sends `USER frank\r\n`: `:server 461 * USER :Not enough parameters\r\n`
  - Uses `*` as target (client may not have nickname yet)
  - Command name "USER" appears as parameter
  - State: No change

- **State changes**:
  - Success path:
    - `client.registration`: Unregistered → HaveUser (or → Registered if NICK already sent)
    - `client.username`: empty → provided username
    - `client.realname`: empty → provided realname
  - Error path: No state changes

- **Test ref**:
  - `features/connection.feature`:
    - Lines 11-16: USER after NICK (completes registration)
    - Lines 20-25: USER before NICK (waits for NICK)
    - Lines 48-50: Duplicate USER after registration (ERR_ALREADYREGISTRED)
    - Lines 53-56: Missing parameters (ERR_NEEDMOREPARAMS)
  - `tests/steps/connection_steps.py`:
    - Lines 147-198: send_user step implementation
    - Lines 168-169: Already registered check
    - Lines 214-223: Raw command with missing params
  - `tests/irc_client.py`:
    - Lines 35-44: send_user format (USER command with trailing parameter)
  - `tests/unit/test_irc_client.py`:
    - Lines 38-46: USER command format validation

- **Skeleton ref**:
  - `src/handlers.odin`:
    - Lines 9-13: `handle_user` proc signature
  - `src/validation.odin`:
    - Lines 18-21: `validate_user_params` proc
  - `src/replies.odin`:
    - Lines 12-13: ERR_NEEDMOREPARAMS, ERR_ALREADYREGISTRED constants
    - Lines 56-62: Error reply send functions
  - `src/client.odin`:
    - Lines 42-44: `client_set_userinfo` proc
    - Lines 18-19: username and realname fields

- **Edge cases**:
  - **USER sent twice before NICK**: Second USER overwrites first (no error sent)
  - **USER with empty realname**: `USER alice 0 * :\r\n` → empty string is valid
  - **USER with spaces in username**: Username is first parameter (no spaces), spaces only in realname
  - **Mode and unused parameters**: Ignored by server, stored but not validated
  - **Realname with `:` inside**: Trailing parameter can contain `:` (e.g., `:Name: Alice`)

---

### Registration Sequence — Combined NICK+USER → Welcome Flow

- **Input bytes**: Two commands in either order
  - Order A: `NICK alice\r\n` followed by `USER alice 0 * :Alice Smith\r\n`
  - Order B: `USER bob 0 * :Bob Jones\r\n` followed by `NICK bob\r\n`

- **Behavior**:
  - Server tracks registration progress via RegistrationState enum:
    - Initial: Unregistered (0 of 2 commands received)
    - After NICK: HaveNick (1 of 2 commands received)
    - After USER: HaveUser (1 of 2 commands received)
    - After both: Registered (2 of 2 commands received)
  - When second command completes registration:
    - Validate both NICK and USER were successful (no errors)
    - Send welcome sequence (4 numeric replies)
    - Update client registration state to Registered
    - Client is now allowed to send other IRC commands (JOIN, PRIVMSG, etc.)

- **Output (success)**:
  - Four numeric replies sent in sequence:
    1. **RPL_WELCOME (001)**: `:server 001 <nickname> :Welcome\r\n`
    2. **RPL_YOURHOST (002)**: `:server 002 <nickname> :Your host\r\n`
    3. **RPL_CREATED (003)**: `:server 003 <nickname> :Created\r\n`
    4. **RPL_MYINFO (004)**: `:server 004 <nickname> :Server info\r\n`
  - All replies use the client's nickname as target
  - Order is critical: 001 → 002 → 003 → 004

- **State changes**:
  - `client.registration`: HaveNick or HaveUser → Registered
  - `server.nicknames[nickname]`: Already set from NICK command
  - Client is now fully registered and can interact with IRC

- **Test ref**:
  - `features/connection.feature`:
    - Lines 9-16: Scenario "Successful registration with NICK then USER"
    - Lines 18-25: Scenario "Successful registration with USER then NICK"
    - Lines 13-16 and 22-25: Both scenarios assert all 4 RPL codes
  - `tests/steps/connection_steps.py`:
    - Lines 119-124: Welcome sequence mock in send_nick
    - Lines 173-178: Welcome sequence mock in send_user
    - Lines 226-271: Verification steps for RPL_WELCOME, RPL_YOURHOST, RPL_CREATED, RPL_MYINFO

- **Skeleton ref**:
  - `src/replies.odin`:
    - Lines 4-7: RPL_WELCOME, RPL_YOURHOST, RPL_CREATED, RPL_MYINFO constants
    - Lines 15-37: Welcome sequence send functions
  - `src/client.odin`:
    - Lines 7-12: RegistrationState enum (Unregistered → HaveNick/HaveUser → Registered)
    - Lines 47-50: `client_is_registered` proc
  - `src/handlers.odin`:
    - Lines 3-13: handle_nick and handle_user (both check for registration completion)

- **Edge cases**:
  - **Multiple NICK or USER before registration**: Last valid command wins
  - **Client sends commands before registration**: Should be rejected (not part of Connection feature)
  - **Welcome sequence interrupted**: If client disconnects mid-sequence, cleanup required
  - **Server name in replies**: `:server` is used; actual server hostname not yet implemented

---

## Protocol Format Standards

### Message Structure
- **Line terminator**: All messages MUST end with `\r\n` (CRLF)
- **Prefix format**: `:<prefix> ` (colon, prefix text, space) — optional for client commands, required for server replies
- **Command format**: `COMMAND` (uppercase, though case-insensitive in IRC)
- **Parameters**: Space-separated
- **Trailing parameter**: Last parameter starting with `:` can contain spaces

### Numeric Reply Format
- **Structure**: `:<server> <code> <target> [params] :<trailing>\r\n`
- **Server prefix**: `:server` (literal string, not dynamic)
- **Code**: 3-digit numeric (e.g., "001", "433")
- **Target**: Client nickname, or `*` if no nickname assigned
- **Trailing**: Message text after final `:` separator

### Error Reply Conventions
- **Target when no nickname**: Use `*` as placeholder
- **Target when nickname exists**: Use client's current nickname
- **Nickname in error**: For ERR_NICKNAMEINUSE and ERR_ERRONEUSNICKNAME, include attempted nickname as parameter
- **Command in error**: For ERR_NEEDMOREPARAMS, include command name as parameter

---

## State Machine Contract

### RegistrationState Enum Values
1. **Unregistered** (initial state)
   - No NICK or USER received
   - Client cannot send other commands yet

2. **HaveNick** (partial registration)
   - NICK received and validated
   - Waiting for USER

3. **HaveUser** (partial registration)
   - USER received and validated
   - Waiting for NICK

4. **Registered** (complete registration)
   - Both NICK and USER received
   - Welcome sequence sent
   - Client can now use full IRC commands

### State Transitions
- `Unregistered + valid NICK` → `HaveNick`
- `Unregistered + valid USER` → `HaveUser`
- `HaveNick + valid USER` → `Registered` (send welcome)
- `HaveUser + valid NICK` → `Registered` (send welcome)
- `Registered + USER` → error (ERR_ALREADYREGISTRED)
- `Registered + NICK` → (not defined in Connection feature, would be nickname change)

### Thread Safety
- **Server.nicknames map**: Protected by server-level mutex
- **Client state fields**: Protected by client-level mutex
- **Registration state transitions**: Atomic within handler functions

---

## Validation Rules Summary

### Nickname Validation
- **Not empty**: ERR_NONICKNAMEGIVEN (431)
- **Max length**: 16 characters, ERR_ERRONEUSNICKNAME (432) if exceeded
- **First character**: Must not be a digit (0-9), ERR_ERRONEUSNICKNAME (432)
- **No spaces**: ERR_ERRONEUSNICKNAME (432)
- **Uniqueness**: ERR_NICKNAMEINUSE (433) if already registered

### USER Validation
- **Parameter count**: Requires 4 parameters (username, mode, unused, realname), ERR_NEEDMOREPARAMS (461)
- **Already registered**: ERR_ALREADYREGISTRED (462) if sent after registration complete

---

## Test Coverage Matrix

| Scenario | NICK | USER | Expected Reply | State Transition |
|----------|------|------|----------------|------------------|
| NICK → USER (success) | `NICK alice\r\n` | `USER alice 0 * :Alice Smith\r\n` | 001, 002, 003, 004 | Unregistered → HaveNick → Registered |
| USER → NICK (success) | `NICK bob\r\n` | `USER bob 0 * :Bob Jones\r\n` | 001, 002, 003, 004 | Unregistered → HaveUser → Registered |
| NICK in use | `NICK alice\r\n` (alice exists) | — | 433 | No change |
| NICK invalid (digit start) | `NICK 123invalid\r\n` | — | 432 | No change |
| NICK invalid (spaces) | `NICK nick with spaces\r\n` | — | 432 | No change |
| NICK invalid (too long) | `NICK verylongnickname123\r\n` | — | 432 | No change |
| NICK empty | `NICK \r\n` | — | 431 | No change |
| USER duplicate | — | `USER eve2 0 * :Eve Again\r\n` (eve registered) | 462 | No change |
| USER missing params | — | `USER frank\r\n` | 461 | No change |

---

## Conflict Analysis Summary

All clauses are **aligned** — Python tests and Odin skeleton are compatible:

- **NICK command**: Tests expect validation (empty, format, uniqueness), skeleton provides `validate_nickname` and `server_register_nickname`
- **USER command**: Tests expect param validation and registration check, skeleton provides `validate_user_params` and registration state
- **Registration sequence**: Tests expect 4-reply welcome sequence, skeleton provides `send_welcome` and individual RPL functions
- **State machine**: Tests assume order-independent registration, skeleton provides RegistrationState enum (HaveNick, HaveUser, Registered)
- **Error codes**: Tests assert exact numeric codes, skeleton provides RFC 1459 constants (431-433, 461-462)
- **Message format**: Tests validate CRLF and trailing params, skeleton provides `message_parse` for protocol parsing

No conflicts detected. Contract is ready for Stage 5 (Implementation).

---

## Implementation Checklist (Stage 5)

When implementing Odin procs, ensure compliance with:

- [ ] All input bytes match exact format (CRLF, colons, spacing)
- [ ] All output bytes match exact format (prefix, code, target, trailing)
- [ ] State transitions follow RegistrationState enum rules
- [ ] Validation functions return appropriate error codes
- [ ] Welcome sequence sends exactly 4 replies in order (001 → 002 → 003 → 004)
- [ ] Mutex locking prevents race conditions on nicknames map and client state
- [ ] Error replies use `*` when client has no nickname
- [ ] Trailing parameter handling preserves spaces in realname
- [ ] Registration completion triggers atomically on second command (NICK or USER)

---

**Contract Status**: ✅ AGREED — Ready for Stage 5 Implementation

**Signed**: Stage 4 Agent (Contract Agreement)
**Date**: 2026-02-05

---

## Channels

### JOIN — Join Channel

- **Input bytes**: `JOIN <channel>\r\n`
  - Example: `JOIN #test\r\n`
  - Example (invalid): `JOIN invalid\r\n` (no # prefix)
  - Example (multiple): `JOIN #test,#lobby\r\n` (not implemented in MVP)

- **Behavior**:
  - Server parses JOIN command and extracts channel name parameter
  - Server validates channel name using rules:
    - Must not be empty
    - Must start with `#`
  - If channel name invalid → ERR_NOSUCHCHANNEL
  - If valid:
    - Lock server.clients_mutex (thread safety)
    - Look up channel in server.channels map
    - If channel doesn't exist → create new channel via channel_create
    - Add client to channel.members map via channel_add_member
    - Add channel to client.channels map via client_join_channel
    - Format JOIN echo message: `:<nick>!<nick>@localhost JOIN <channel>\r\n`
    - Broadcast JOIN echo to ALL channel members (including joiner) via server_broadcast_to_channel
    - Send RPL_NAMREPLY (353) with sorted list of all nicks in channel (to joiner only)
    - Send RPL_ENDOFNAMES (366) to joiner
    - Unlock server.clients_mutex

- **Output (success — joiner receives)**:
  - **JOIN echo**: `:<nick>!<nick>@localhost JOIN <channel>\r\n`
    - Example: `:alice!alice@localhost JOIN #test\r\n`
    - Format: prefix = `nick!nick@localhost`, command = `JOIN`, params = `[channel]`, no trailing
  - **RPL_NAMREPLY (353)**: `:server 353 <nick> = <channel> :<sorted space-separated nicks>\r\n`
    - Example: `:server 353 alice = #test :alice bob\r\n`
    - Nicks are sorted lexicographically (Python `sorted()` == Odin bubble sort)
    - Format: code 353, params = `["=", channel]`, trailing = sorted nicks joined with space
  - **RPL_ENDOFNAMES (366)**: `:server 366 <nick> <channel> :End of /NAMES list\r\n`
    - Example: `:server 366 alice #test :End of /NAMES list\r\n`
    - Format: code 366, params = `[channel]`, trailing = "End of /NAMES list"

- **Output (success — existing members receive)**:
  - **JOIN echo**: `:<nick>!<nick>@localhost JOIN <channel>\r\n`
    - Example: When bob joins #lobby where alice is already present, alice receives: `:bob!bob@localhost JOIN #lobby\r\n`
    - Same format as joiner's JOIN echo
    - Sent via server_broadcast_to_channel with exclude=nil (all members get notification)

- **Output (error — invalid channel name)**:
  - **ERR_NOSUCHCHANNEL (403)**: `:server 403 <nick> <channel> :No such channel\r\n`
  - Example: `:server 403 alice invalid :No such channel\r\n`
  - Format: code 403, params = `[channel]`, trailing = "No such channel"
  - State: No change

- **State changes**:
  - Success path:
    - `server.channels[channel_name]`: nil → ^Channel (if new channel)
    - `channel.members[client]`: false → true
    - `client.channels[channel_name]`: false → true
  - Error path: No state changes

- **Test ref**:
  - `features/channels.feature`:
    - Lines 11-15: User creates and joins new channel
    - Lines 17-23: Second user joins existing channel
    - Lines 25-29: User joins multiple channels
    - Lines 38-40: Invalid channel name (ERR_NOSUCHCHANNEL)
  - `tests/steps/channels_steps.py`:
    - Lines 13-16: client_has_joined_channel step (precondition)
    - Lines 19-22: client_joins_channel step
    - Lines 31-34: client_sends_join_raw step (for invalid names)
    - Lines 43-47: Exact message verification
    - Lines 50-57: RPL_NAMREPLY verification
    - Lines 60-65: RPL_ENDOFNAMES verification
  - `tests/mock_irc_server.py`:
    - Lines 109-118: validate_channel_name (must start with #)
    - Lines 120-173: process_join (full JOIN logic)
    - Lines 156: JOIN echo format `f":{nick}!{nick}@localhost JOIN {channel}\r\n"`
    - Lines 159: RPL_NAMREPLY format `f":server 353 {nick} = {channel} :{all_nicks}\r\n"`
    - Lines 162: RPL_ENDOFNAMES format `f":server 366 {nick} {channel} :End of /NAMES list\r\n"`
    - Lines 159: Nicks sorted via Python `sorted()`
  - `tests/server_backend.py`:
    - Lines 161-183: MockBackend.send_join (feeds joiner and member responses)

- **Skeleton ref**:
  - `src/handlers.odin`:
    - Lines 147-195: handle_join proc
    - Lines 156-161: Validation and error handling
    - Lines 163-175: Channel creation and membership
    - Lines 177-190: JOIN echo formatting and broadcast
    - Lines 192-194: NAMES list replies
  - `src/validation.odin`:
    - Lines 86-98: validate_channel_name proc
  - `src/channel.odin`:
    - Lines 6-9: Channel struct (name, members map)
    - Lines 12-17: channel_create proc
    - Lines 25-28: channel_add_member proc
  - `src/client.odin`:
    - Lines 24: Client.channels field (map[string]bool)
    - Lines 171-174: client_join_channel proc
  - `src/server.odin`:
    - Lines 17: Server.channels field (map[string]^Channel)
    - Lines 203-220: server_broadcast_to_channel proc
  - `src/message.odin`:
    - Lines 110-140: message_format proc (formats Message → IRC string)
  - `src/replies.odin`:
    - Lines 152-189: send_rpl_namreply proc (includes sorting)
    - Lines 193-197: send_rpl_endofnames proc
    - Lines 200-205: send_err_nosuchchannel proc

- **Edge cases**:
  - **Client joins same channel twice**: Not tested in MVP; behavior undefined (likely no-op or duplicate notification)
  - **Multiple clients join simultaneously**: server.clients_mutex prevents race conditions
  - **Channel name case sensitivity**: Channels are case-sensitive (#Test ≠ #test)
  - **Empty channel**: First joiner creates channel; channel destroyed when last member leaves
  - **Nick sorting**: Must match Python `sorted()` behavior — Odin uses bubble sort (lines 165-171 in replies.odin)

---

### PART — Leave Channel

- **Input bytes**: `PART <channel> [:<reason>]\r\n`
  - Example (no reason): `PART #test\r\n`
  - Example (with reason): `PART #test :Goodbye\r\n`
  - Reason is optional trailing parameter

- **Behavior**:
  - Server parses PART command and extracts channel name parameter
  - Optional: Extract reason from trailing parameter (if present)
  - Lock server.clients_mutex (thread safety)
  - Validate channel exists in server.channels map
  - If channel doesn't exist → ERR_NOSUCHCHANNEL
  - Validate client is member of channel via channel_is_member
  - If client not in channel → ERR_NOTONCHANNEL
  - If valid:
    - Format PART message with optional reason: `:<nick>!<nick>@localhost PART <channel> [:<reason>]\r\n`
    - Broadcast PART echo to ALL channel members (including leaver) via server_broadcast_to_channel
    - Remove client from channel.members via channel_remove_member
    - Remove channel from client.channels via client_leave_channel
    - If channel is now empty → destroy channel and remove from server.channels
  - Unlock server.clients_mutex

- **Output (success — with reason)**:
  - **PART echo**: `:<nick>!<nick>@localhost PART <channel> :<reason>\r\n`
  - Example: `:alice!alice@localhost PART #test :Goodbye\r\n`
  - Format: prefix = `nick!nick@localhost`, command = `PART`, params = `[channel]`, trailing = reason
  - Sent to leaver AND all remaining members

- **Output (success — no reason)**:
  - **PART echo**: `:<nick>!<nick>@localhost PART <channel>\r\n`
  - Example: `:alice!alice@localhost PART #test\r\n`
  - Format: prefix = `nick!nick@localhost`, command = `PART`, params = `[channel]`, no trailing
  - Sent to leaver AND all remaining members

- **Output (error — channel doesn't exist)**:
  - **ERR_NOSUCHCHANNEL (403)**: `:server 403 <nick> <channel> :No such channel\r\n`
  - Example: `:server 403 alice #nonexistent :No such channel\r\n`
  - Format: code 403, params = `[channel]`, trailing = "No such channel"
  - State: No change

- **Output (error — client not in channel)**:
  - **ERR_NOTONCHANNEL (442)**: `:server 442 <nick> <channel> :You're not on that channel\r\n`
  - Example: `:server 442 alice #test :You're not on that channel\r\n`
  - Format: code 442, params = `[channel]`, trailing = "You're not on that channel"
  - State: No change

- **State changes**:
  - Success path:
    - `channel.members[client]`: true → deleted
    - `client.channels[channel_name]`: true → deleted
    - `server.channels[channel_name]`: ^Channel → deleted (if channel now empty)
  - Error path: No state changes

- **Test ref**:
  - `features/channels.feature`:
    - Lines 31-36: User leaves channel with reason
    - Lines 42-44: PART from non-existent channel (ERR_NOSUCHCHANNEL)
    - Lines 46-49: PART from channel user is not in (ERR_NOTONCHANNEL)
  - `tests/steps/channels_steps.py`:
    - Lines 25-28: client_sends_part_with_reason step
    - Lines 37-40: client_sends_part step (no reason)
    - Lines 68-72: ERR_NOSUCHCHANNEL verification
    - Lines 75-79: ERR_NOTONCHANNEL verification
  - `tests/mock_irc_server.py`:
    - Lines 175-230: process_part (full PART logic)
    - Lines 205-208: PART message formatting (with/without reason)
  - `tests/server_backend.py`:
    - Lines 185-208: MockBackend.send_part (feeds leaver and member responses)

- **Skeleton ref**:
  - `src/handlers.odin`:
    - Lines 197-252: handle_part proc
    - Lines 199-203: Parameter validation
    - Lines 205-221: Channel and membership validation
    - Lines 223-238: PART echo formatting (with optional reason)
    - Lines 240-241: Broadcast
    - Lines 243-251: Client removal and channel cleanup
  - `src/channel.odin`:
    - Lines 30-35: channel_remove_member proc (returns bool for empty check)
    - Lines 37-40: channel_is_member proc
    - Lines 19-23: channel_destroy proc
  - `src/client.odin`:
    - Lines 176-180: client_leave_channel proc
  - `src/replies.odin`:
    - Lines 208-214: send_err_notonchannel proc

- **Edge cases**:
  - **PART with empty reason**: `PART #test :\r\n` → empty trailing is valid, treated as no reason
  - **PART from channel doesn't clean up nickname**: Client can PART all channels but remain connected
  - **Last member leaves**: Channel is destroyed and removed from server.channels
  - **PART reason with `:` inside**: Trailing parameter can contain `:` (e.g., `:Reason: leaving`)
  - **Client leaves multiple channels**: Client.channels map tracks all joined channels

---

## Message Format Alignment — Channels Feature

### JOIN Echo Format
- **Mock produces**: `f":{nick}!{nick}@localhost JOIN {channel}\r\n"` (line 156, mock_irc_server.py)
- **Odin produces**: `message_format(&join_msg)` where:
  - `join_msg.prefix = fmt.aprintf("%s!%s@localhost", client.nickname, client.nickname)` (line 179, handlers.odin)
  - `join_msg.command = "JOIN"` (line 181, handlers.odin)
  - `join_msg.params = [channel_name]` (line 184, handlers.odin)
  - No trailing parameter
- **Alignment**: ✅ ALIGNED — `message_format` produces `:<prefix> <command> <params[0]>\r\n`

### RPL_NAMREPLY Format (353)
- **Mock produces**: `f":server 353 {nick} = {channel} :{all_nicks}\r\n"` (line 160, mock_irc_server.py)
  - Nicks sorted via `sorted([self.clients[c]["nick"] for c in self.channels[channel]])` (line 159)
- **Odin produces**: `format_reply(server, client, RPL_NAMREPLY, []string{"=", channel.name}, names_list)` (line 187, replies.odin)
  - Nicks sorted via bubble sort (lines 165-171, replies.odin)
  - `format_reply` produces `:server 353 <nick> <params[0]> <params[1]> :<trailing>\r\n` (lines 103-125, replies.odin)
- **Alignment**: ✅ ALIGNED — Both produce `:server 353 <nick> = <channel> :<sorted nicks>\r\n`
- **Sorting**: Python `sorted()` == lexicographic, Odin bubble sort == lexicographic (string comparison via `>`)

### RPL_ENDOFNAMES Format (366)
- **Mock produces**: `f":server 366 {nick} {channel} :End of /NAMES list\r\n"` (line 162, mock_irc_server.py)
- **Odin produces**: `format_reply(server, client, RPL_ENDOFNAMES, []string{channel_name}, "End of /NAMES list")` (line 195, replies.odin)
  - `format_reply` produces `:server 366 <nick> <params[0]> :<trailing>\r\n`
- **Alignment**: ✅ ALIGNED — Both produce `:server 366 <nick> <channel> :End of /NAMES list\r\n`

### PART Message Format (with reason)
- **Mock produces**: `f":{nick}!{nick}@localhost PART {channel} :{reason}\r\n"` (line 206, mock_irc_server.py)
- **Odin produces**: `message_format(&part_msg)` where:
  - `part_msg.prefix = fmt.aprintf("%s!%s@localhost", client.nickname, client.nickname)` (line 225, handlers.odin)
  - `part_msg.command = "PART"` (line 227, handlers.odin)
  - `part_msg.params = [channel_name]` (line 230, handlers.odin)
  - `part_msg.trailing = message.trailing` (if reason provided, line 234, handlers.odin)
- **Alignment**: ✅ ALIGNED — `message_format` produces `:<prefix> <command> <params[0]> :<trailing>\r\n`

### PART Message Format (no reason)
- **Mock produces**: `f":{nick}!{nick}@localhost PART {channel}\r\n"` (line 208, mock_irc_server.py)
- **Odin produces**: `message_format(&part_msg)` where trailing is empty (line 234 skipped if no reason)
- **Alignment**: ✅ ALIGNED — `message_format` omits ` :<trailing>` section when `len(message.trailing) == 0` (line 132, message.odin)

### ERR_NOSUCHCHANNEL Format (403)
- **Mock produces**: `f":server 403 {nick} {channel} :No such channel\r\n"` (line 136, mock_irc_server.py for JOIN, line 192 for PART)
- **Odin produces**: `format_reply(server, client, ERR_NOSUCHCHANNEL, []string{channel_name}, "No such channel")` (line 202, replies.odin)
- **Alignment**: ✅ ALIGNED — Both produce `:server 403 <nick> <channel> :No such channel\r\n`

### ERR_NOTONCHANNEL Format (442)
- **Mock produces**: `f":server 442 {nick} {channel} :You're not on that channel\r\n"` (line 199, mock_irc_server.py)
- **Odin produces**: `format_reply(server, client, ERR_NOTONCHANNEL, []string{channel_name}, "You're not on that channel")` (line 210, replies.odin)
- **Alignment**: ✅ ALIGNED — Both produce `:server 442 <nick> <channel> :You're not on that channel\r\n`

---

## ServerBackend Interface Gaps — CRITICAL FOR S6

### Current State
- **ServerBackend base class** (server_backend.py, lines 6-69):
  - Has: `setup_client`, `setup_registered_client`, `send_nick`, `send_user`, `send_raw`
  - Missing: `send_join`, `send_part`, `get_client_channels`

- **MockBackend** (server_backend.py, lines 71-224):
  - Has: `send_join` (lines 161-183), `send_part` (lines 185-208), `get_client_channels` (lines 210-223)
  - Status: ✅ COMPLETE — All channel methods implemented

- **RealBackend** (server_backend.py, lines 226-364):
  - Has: Connection-related methods only
  - Missing: `send_join`, `send_part`, `get_client_channels`
  - Status: ⚠️ INCOMPLETE — Needs channel methods for S6

### Required Changes for S6
1. **Add to ServerBackend base class** (abstract interface):
   ```python
   def send_join(self, client_name, channel):
       raise NotImplementedError

   def send_part(self, client_name, channel, reason=None):
       raise NotImplementedError

   def get_client_channels(self, client_name):
       raise NotImplementedError
   ```

2. **Implement in RealBackend**:
   - `send_join`: Send `JOIN <channel>\r\n`, read JOIN echo + RPL_NAMREPLY + RPL_ENDOFNAMES
   - `send_part`: Send `PART <channel> [:<reason>]\r\n`, read PART echo
   - `get_client_channels`: Query server state (may need new server endpoint or client-side tracking)

3. **Multi-client notification handling**:
   - When bob joins #lobby where alice is, alice MUST receive bob's JOIN echo
   - RealBackend needs to read responses for OTHER clients (not just the sender)
   - **This is the hardest S6 challenge** — requires polling multiple sockets
   - Possible solutions:
     - Read ALL client sockets after every operation (slow but simple)
     - Use separate read threads per client (complex threading)
     - Use `select()` on all client sockets (best performance)

### S6 Integration Strategy
- **Phase 1**: Add `send_join`, `send_part`, `get_client_channels` stubs to RealBackend
- **Phase 2**: Implement sender-side (client who sent JOIN/PART gets responses)
- **Phase 3**: Implement observer-side (other clients in channel get notifications)
- **Phase 4**: Handle edge cases (empty channels, simultaneous joins, etc.)

---

## Conflict Analysis Summary — Channels Feature

All clauses are **aligned** — Python tests and Odin skeleton are compatible:

- **JOIN command**: Tests expect validation (# prefix), channel creation, membership, JOIN echo broadcast, NAMES list. Skeleton provides `validate_channel_name`, `channel_create`, `channel_add_member`, `server_broadcast_to_channel`, `send_rpl_namreply`, `send_rpl_endofnames`.
- **PART command**: Tests expect channel existence check, membership check, PART echo broadcast, channel cleanup. Skeleton provides `channel_is_member`, `channel_remove_member`, `channel_destroy`, `server_broadcast_to_channel`.
- **Message formats**: Tests expect exact byte sequences. Skeleton uses `message_format` and `format_reply` which produce matching output.
- **Nick sorting**: Tests use Python `sorted()`, skeleton uses bubble sort — both lexicographic.
- **Multi-client notification**: Tests feed responses to multiple clients via `member_responses` dict. Skeleton uses `server_broadcast_to_channel` to iterate all channel members.
- **Error codes**: Tests assert 403 (ERR_NOSUCHCHANNEL) and 442 (ERR_NOTONCHANNEL). Skeleton provides matching constants and send functions.

**One gap identified**: RealBackend missing channel methods for S6 — will need implementation before integration tests can run.

No conflicts detected. Contract is ready for Stage 5 (Implementation).

---

## Implementation Checklist (Stage 5) — Channels Feature

When implementing Odin procs, ensure compliance with:

- [ ] JOIN validates channel name (must start with #)
- [ ] JOIN creates channel if it doesn't exist
- [ ] JOIN adds client to channel.members and channel to client.channels
- [ ] JOIN echo broadcast to ALL members (including joiner) uses exact format `:<nick>!<nick>@localhost JOIN <channel>\r\n`
- [ ] RPL_NAMREPLY nicks are sorted lexicographically (bubble sort in send_rpl_namreply)
- [ ] RPL_NAMREPLY format is `:server 353 <nick> = <channel> :<nicks>\r\n`
- [ ] RPL_ENDOFNAMES format is `:server 366 <nick> <channel> :End of /NAMES list\r\n`
- [ ] PART validates channel exists (ERR_NOSUCHCHANNEL if not)
- [ ] PART validates client membership (ERR_NOTONCHANNEL if not member)
- [ ] PART echo includes optional reason as trailing parameter
- [ ] PART echo format (with reason) is `:<nick>!<nick>@localhost PART <channel> :<reason>\r\n`
- [ ] PART echo format (no reason) is `:<nick>!<nick>@localhost PART <channel>\r\n`
- [ ] PART broadcast to ALL members (including leaver)
- [ ] PART removes client from channel.members and channel from client.channels
- [ ] PART destroys empty channels and removes from server.channels
- [ ] All channel operations hold server.clients_mutex for thread safety
- [ ] ERR_NOSUCHCHANNEL format is `:server 403 <nick> <channel> :No such channel\r\n`
- [ ] ERR_NOTONCHANNEL format is `:server 442 <nick> <channel> :You're not on that channel\r\n`

---

**Contract Status**: ✅ AGREED — Ready for Stage 5 Implementation

**Signed**: Stage 4 Agent (Contract Agreement)
**Date**: 2026-02-06 (Channels feature appended)

---

## Messaging

### PRIVMSG — Private Message to Channel or User

- **Input bytes**: `PRIVMSG <target> :<text>\r\n`
  - Example (channel): `PRIVMSG #test :Hello everyone!\r\n`
  - Example (user): `PRIVMSG bob :Hi Bob, private message\r\n`
  - Example (missing recipient): `PRIVMSG\r\n`
  - Example (missing text): `PRIVMSG bob\r\n`

- **Behavior**:
  - Server parses PRIVMSG command and extracts target and message text
  - Validate recipient parameter exists (len(params) > 0) → ERR_NORECIPIENT if missing
  - Validate message text exists (trailing parameter or params[1]) → ERR_NOTEXTTOSEND if missing
  - Determine if target is channel (starts with #) or user (nickname)
  - **Channel path**:
    - Look up channel in server.channels map
    - If channel doesn't exist → ERR_NOSUCHCHANNEL
    - Validate sender is member of channel → ERR_CANNOTSENDTOCHAN if not
    - Format PRIVMSG with sender prefix: `:<sender>!<sender>@localhost PRIVMSG <channel> :<text>\r\n`
    - Broadcast to all channel members EXCEPT sender (no echo)
  - **User path**:
    - Look up target client by nickname (server_find_client_by_nickname)
    - If target doesn't exist → ERR_NOSUCHNICK
    - Format PRIVMSG with sender prefix: `:<sender>!<sender>@localhost PRIVMSG <target> :<text>\r\n`
    - Send to target client only (no echo to sender)

- **Output (success — channel message to recipients)**:
  - **PRIVMSG message**: `:<sender>!<sender>@localhost PRIVMSG <channel> :<text>\r\n`
  - Example: `:alice!alice@localhost PRIVMSG #test :Hello everyone!\r\n`
  - Format: prefix = `sender!sender@localhost`, command = `PRIVMSG`, params = `[channel]`, trailing = text
  - Sent to all channel members EXCEPT sender
  - Sender receives NO echo

- **Output (success — direct message to target)**:
  - **PRIVMSG message**: `:<sender>!<sender>@localhost PRIVMSG <target> :<text>\r\n`
  - Example: `:alice!alice@localhost PRIVMSG bob :Hi Bob, private message\r\n`
  - Format: prefix = `sender!sender@localhost`, command = `PRIVMSG`, params = `[target]`, trailing = text
  - Sent to target client only
  - Sender receives NO echo

- **Output (error — no such user)**:
  - **ERR_NOSUCHNICK (401)**: `:server 401 <sender> <target> :No such nick/channel\r\n`
  - Example: `:server 401 alice nonexistent :No such nick/channel\r\n`
  - Format: code 401, params = `[target]`, trailing = "No such nick/channel"
  - State: No change

- **Output (error — no such channel)**:
  - **ERR_NOSUCHCHANNEL (403)**: `:server 403 <sender> <channel> :No such channel\r\n`
  - Example: `:server 403 alice #nonexistent :No such channel\r\n`
  - Format: code 403, params = `[channel]`, trailing = "No such channel"
  - State: No change

- **Output (error — cannot send to channel)**:
  - **ERR_CANNOTSENDTOCHAN (404)**: `:server 404 <sender> <channel> :Cannot send to channel\r\n`
  - Example: `:server 404 alice #private :Cannot send to channel\r\n`
  - Format: code 404, params = `[channel]`, trailing = "Cannot send to channel"
  - Condition: Sender is not a member of the channel
  - State: No change

- **Output (error — no recipient)**:
  - **ERR_NORECIPIENT (411)**: `:server 411 <sender> :No recipient given (PRIVMSG)\r\n`
  - Example: `:server 411 alice :No recipient given (PRIVMSG)\r\n`
  - Format: code 411, params = `[]`, trailing = "No recipient given (PRIVMSG)"
  - Condition: PRIVMSG command sent with no parameters
  - State: No change

- **Output (error — no text to send)**:
  - **ERR_NOTEXTTOSEND (412)**: `:server 412 <sender> :No text to send\r\n`
  - Example: `:server 412 alice :No text to send\r\n`
  - Format: code 412, params = `[]`, trailing = "No text to send"
  - Condition: PRIVMSG has recipient but no message text
  - State: No change

- **State changes**:
  - Success path: No state changes (messages are transient, not stored)
  - Error path: No state changes

- **Test ref**:
  - `features/messaging.feature`:
    - Lines 12-17: User sends message to channel
    - Lines 19-26: Broadcast to multiple channel members
    - Lines 28-31: Direct message to another user
    - Lines 33-35: Cannot send to non-existent user (ERR_NOSUCHNICK)
    - Lines 37-39: Cannot send to non-existent channel (ERR_NOSUCHCHANNEL)
    - Lines 41-44: Cannot send to channel user is not in (ERR_CANNOTSENDTOCHAN)
    - Lines 46-48: Missing recipient (ERR_NORECIPIENT)
    - Lines 50-52: Missing text (ERR_NOTEXTTOSEND)
  - `tests/steps/messaging_steps.py`:
    - Lines 14-17: client_sends_privmsg step
    - Lines 20-25: client_sends_raw_command step
    - Lines 28-32: exact message verification
    - Lines 35-42: no echo verification
    - Lines 45-77: Error code verification steps
  - `tests/mock_irc_server.py`:
    - Lines 269-334: process_privmsg (full PRIVMSG logic)
    - Lines 256-265: process_raw parameter validation
    - Line 302: Channel PRIVMSG format `f":{sender_nick}!{sender_nick}@localhost PRIVMSG {target} :{message_text}\r\n"`
    - Line 328: Direct PRIVMSG format `f":{sender_nick}!{sender_nick}@localhost PRIVMSG {target} :{message_text}\r\n"`
    - Line 303-305: Broadcast to all members except sender
  - `tests/server_backend.py`:
    - Lines 106-117: ServerBackend.send_privmsg interface
    - Lines 274-298: MockBackend.send_privmsg implementation
    - **RealBackend.send_privmsg**: ⚠️ **MISSING** — gap for S6

- **Skeleton ref**:
  - `src/handlers.odin`:
    - Lines 154-177: handle_privmsg proc (stub with TODO comments)
    - Lines 156-160: Parameter validation TODOs
    - Lines 162-167: Channel message TODOs
    - Lines 169-172: User message TODOs
    - Lines 174-176: Error case TODOs
  - `src/replies.odin`:
    - Lines 15-19: Error code constants (ERR_NOSUCHNICK=401, ERR_CANNOTSENDTOCHAN=404, ERR_NORECIPIENT=411, ERR_NOTEXTTOSEND=412)
    - Lines 222-228: send_err_nosuchnick proc (stub)
    - Lines 230-236: send_err_cannotsendtochan proc (stub)
    - Lines 238-244: send_err_norecipient proc (stub)
    - Lines 246-251: send_err_notexttosend proc (stub)
    - Lines 204-209: send_err_nosuchchannel proc (already implemented for Channels)
  - `src/message.odin`:
    - Lines 110-140: message_format proc (formats Message → IRC string)
  - `src/server.odin`:
    - Lines 203-220: server_broadcast_to_channel proc (already implemented for Channels)
    - TODO: server_find_client_by_nickname proc (needs implementation)

- **Edge cases**:
  - **PRIVMSG echo**: Server MUST NOT echo PRIVMSG back to sender (tests verify no echo)
  - **Empty message text**: `PRIVMSG bob :\r\n` → empty trailing is valid, should be allowed
  - **Channel vs user disambiguation**: Target starting with # is channel, otherwise user
  - **Non-existent vs not-in-channel**: Different error codes (403 vs 404)
  - **Message text with `:` inside**: Trailing parameter can contain `:` (e.g., `:Text: with colons`)
  - **Multiple recipients**: Not supported in this implementation (single target only)

---

## Message Format Alignment — Messaging Feature

### PRIVMSG to Channel Format
- **Mock produces**: `f":{sender_nick}!{sender_nick}@localhost PRIVMSG {target} :{message_text}\r\n"` (line 302, mock_irc_server.py)
- **Odin produces**: `message_format(&privmsg)` where:
  - `privmsg.prefix = fmt.aprintf("%s!%s@localhost", client.nickname, client.nickname)`
  - `privmsg.command = "PRIVMSG"`
  - `privmsg.params = [target]`
  - `privmsg.trailing = message_text`
  - `message_format` produces `:<prefix> <command> <params[0]> :<trailing>\r\n` (line 110-140, message.odin)
- **Alignment**: ✅ ALIGNED — Both produce `:<sender>!<sender>@localhost PRIVMSG <target> :<text>\r\n`

### PRIVMSG to User Format
- Same as channel format, just different target (nickname instead of #channel)
- **Alignment**: ✅ ALIGNED

### ERR_NOSUCHNICK Format (401)
- **Mock produces**: `f":server 401 {sender_nick} {target} :No such nick/channel\r\n"` (line 323, mock_irc_server.py)
- **Odin produces**: `format_reply(server, client, ERR_NOSUCHNICK, []string{target}, "No such nick/channel")`
- **Alignment**: ✅ ALIGNED — Both produce `:server 401 <sender> <target> :No such nick/channel\r\n`

### ERR_NOSUCHCHANNEL Format (403)
- **Mock produces**: `f":server 403 {sender_nick} {target} :No such channel\r\n"` (line 289, mock_irc_server.py)
- **Odin produces**: `format_reply(server, client, ERR_NOSUCHCHANNEL, []string{target}, "No such channel")` (line 207, replies.odin)
- **Alignment**: ✅ ALIGNED — Both produce `:server 403 <sender> <channel> :No such channel\r\n`

### ERR_CANNOTSENDTOCHAN Format (404)
- **Mock produces**: `f":server 404 {sender_nick} {target} :Cannot send to channel\r\n"` (line 296, mock_irc_server.py)
- **Odin produces**: `format_reply(server, client, ERR_CANNOTSENDTOCHAN, []string{channel}, "Cannot send to channel")`
- **Alignment**: ✅ ALIGNED — Both produce `:server 404 <sender> <channel> :Cannot send to channel\r\n`

### ERR_NORECIPIENT Format (411)
- **Mock produces**: `f":server 411 {nick} :No recipient given (PRIVMSG)\r\n"` (line 261, mock_irc_server.py)
- **Odin produces**: `format_reply(server, client, ERR_NORECIPIENT, []string{}, "No recipient given (PRIVMSG)")`
- **Alignment**: ✅ ALIGNED — Both produce `:server 411 <sender> :No recipient given (PRIVMSG)\r\n`

### ERR_NOTEXTTOSEND Format (412)
- **Mock produces**: `f":server 412 {nick} :No text to send\r\n"` (line 265, mock_irc_server.py)
- **Odin produces**: `format_reply(server, client, ERR_NOTEXTTOSEND, []string{}, "No text to send")`
- **Alignment**: ✅ ALIGNED — Both produce `:server 412 <sender> :No text to send\r\n`

---

## ServerBackend Interface Gaps — Messaging Feature

### Current State

- **ServerBackend base class** (server_backend.py, lines 6-117):
  - Has: `setup_client`, `setup_registered_client`, `send_nick`, `send_user`, `send_raw`, `send_join`, `send_part`, `get_client_channels`
  - **Missing**: `send_privmsg`

- **MockBackend** (server_backend.py, lines 120-299):
  - Has: `send_privmsg` (lines 274-298) — ✅ COMPLETE
  - Calls `mock_server.process_privmsg`
  - Feeds sender error responses and recipient messages to clients

- **RealBackend** (server_backend.py, lines 301-525):
  - **Missing**: `send_privmsg` — ⚠️ GAP FOR S6
  - Needs implementation before integration tests can run

### Required Changes for S6

1. **Add to ServerBackend base class** (abstract interface):
   ```python
   def send_privmsg(self, sender_name, target, message_text):
       raise NotImplementedError
   ```

2. **Implement in RealBackend**:
   ```python
   def send_privmsg(self, sender_name, target, message_text):
       client = self.clients[sender_name]
       client.send_raw(f"PRIVMSG {target} :{message_text}")
       time.sleep(0.05)

       # Read error responses (401, 403, 404, 411, 412)
       responses = self._read_responses(client, max_messages=1,
                                        stop_codes=["401", "403", "404", "411", "412"])
       for msg in responses:
           client.messages.append(msg)

       # Multi-client polling for message delivery (same as send_join/send_part)
       for other_name, other_client in self.clients.items():
           if other_name != sender_name:
               other_responses = self._read_responses(other_client, max_messages=1, timeout=0.2)
               for msg in other_responses:
                   other_client.messages.append(msg)

       return responses if responses else []
   ```

3. **Multi-client notification handling**:
   - When alice sends PRIVMSG to #lobby, bob and charlie MUST receive the message
   - RealBackend needs to poll ALL client sockets after send_privmsg (same as send_join)
   - Already solved in Channels feature — same pattern applies here

### S6 Integration Strategy

- **Phase 1**: Add `send_privmsg` stub to RealBackend
- **Phase 2**: Implement error cases (single client, no polling needed)
- **Phase 3**: Implement channel broadcast (multi-client polling, reuse send_join pattern)
- **Phase 4**: Implement direct messages (multi-client polling for target lookup)

---

## Conflict Analysis Summary — Messaging Feature

All clauses are **aligned** — Python tests and Odin skeleton are compatible:

- **PRIVMSG command**: Tests expect parameter validation (recipient, text), target type detection (channel vs user), message formatting, broadcast logic. Skeleton provides stub with TODO comments covering all paths.
- **Channel messaging**: Tests expect channel lookup, membership check, broadcast to all except sender. Skeleton has `server_broadcast_to_channel` already implemented from Channels.
- **User messaging**: Tests expect nickname lookup, direct delivery. Skeleton needs `server_find_client_by_nickname` helper (not yet implemented).
- **Error codes**: Tests assert exact numeric codes (401, 403, 404, 411, 412). Skeleton provides matching constants in replies.odin.
- **Message formats**: Tests expect exact byte sequences. Skeleton uses `message_format` (proven in Connection/Channels) and `format_reply` (proven in Connection/Channels).
- **No echo**: Tests verify sender does NOT receive their own PRIVMSG. Skeleton broadcast functions already support exclude logic.

**One gap identified**: RealBackend missing `send_privmsg` method for S6 — will need implementation before integration tests can run.

**One helper needed**: `server_find_client_by_nickname` proc in server.odin for user message lookup.

No conflicts detected. Contract is ready for Stage 5 (Implementation).

---

## Implementation Checklist (Stage 5) — Messaging Feature

When implementing Odin procs, ensure compliance with:

- [ ] PRIVMSG validates recipient parameter exists (len(params) > 0) → ERR_NORECIPIENT (411)
- [ ] PRIVMSG validates message text exists (trailing or params[1]) → ERR_NOTEXTTOSEND (412)
- [ ] PRIVMSG determines target type (channel if starts with #, else user)
- [ ] Channel PRIVMSG validates channel exists → ERR_NOSUCHCHANNEL (403)
- [ ] Channel PRIVMSG validates sender is member → ERR_CANNOTSENDTOCHAN (404)
- [ ] Channel PRIVMSG format is `:<sender>!<sender>@localhost PRIVMSG <channel> :<text>\r\n`
- [ ] Channel PRIVMSG broadcast to all members EXCEPT sender (no echo)
- [ ] User PRIVMSG validates target user exists → ERR_NOSUCHNICK (401)
- [ ] User PRIVMSG format is `:<sender>!<sender>@localhost PRIVMSG <target> :<text>\r\n`
- [ ] User PRIVMSG sent to target only (no echo to sender)
- [ ] Implement `server_find_client_by_nickname` helper in server.odin
- [ ] ERR_NOSUCHNICK format is `:server 401 <sender> <target> :No such nick/channel\r\n`
- [ ] ERR_CANNOTSENDTOCHAN format is `:server 404 <sender> <channel> :Cannot send to channel\r\n`
- [ ] ERR_NORECIPIENT format is `:server 411 <sender> :No recipient given (PRIVMSG)\r\n`
- [ ] ERR_NOTEXTTOSEND format is `:server 412 <sender> :No text to send\r\n`
- [ ] Implement send_err_nosuchnick using format_reply
- [ ] Implement send_err_cannotsendtochan using format_reply
- [ ] Implement send_err_norecipient using format_reply
- [ ] Implement send_err_notexttosend using format_reply

---

**Contract Status**: ✅ AGREED — Ready for Stage 5 Implementation

**Signed**: Stage 4 Agent (Contract Agreement)
**Date**: 2026-02-09 (Messaging feature appended)

---

## Keepalive

### PING — Server Keepalive Request

- **Input bytes**: `PING [<token>]\r\n`
  - Example (with token): `PING 12345\r\n`
  - Example (empty token): `PING \r\n` or `PING\r\n`
  - Example (complex token): `PING LAG1234567890\r\n`

- **Behavior**:
  - Server parses PING command from client
  - Extracts optional token from message.params[0] (if present)
  - Responds immediately with PONG reply echoing the token
  - No validation or state tracking — all PINGs are valid
  - No error cases — PING always succeeds

- **Output (success — with token)**:
  - **PONG reply**: `PONG localhost :<token>\r\n`
  - Example: Client sends `PING 12345\r\n`, server replies `PONG localhost :12345\r\n`
  - Format: command = `PONG`, params = `[localhost]`, trailing = token
  - Server hostname is literal "localhost" (not dynamic)

- **Output (success — without token)**:
  - **PONG reply**: `PONG localhost\r\n`
  - Example: Client sends `PING\r\n`, server replies `PONG localhost\r\n`
  - Format: command = `PONG`, params = `[localhost]`, no trailing parameter
  - No colon before trailing (empty trailing omitted by message_format)

- **State changes**:
  - None — PING/PONG is stateless in MVP
  - No keepalive tracking implemented

- **Test ref**:
  - `features/keepalive.feature`:
    - Lines 10-12: PING with token → PONG with token
    - Lines 14-20: Multiple PINGs with different tokens
    - Lines 22-24: PING with empty token → PONG without colon
    - Lines 26-28: PING with complex token
  - `tests/steps/keepalive_steps.py`:
    - Lines 14-19: client_sends_ping step (uses regex to allow empty tokens)
    - Calls `server_backend.send_ping(client_name, token)`
  - `tests/mock_irc_server.py`:
    - Lines 269-282: process_ping (PONG reply logic)
    - Line 280: PONG with token format `f"PONG localhost :{token}\r\n"`
    - Line 282: PONG without token format `f"PONG localhost\r\n"`
  - `tests/server_backend.py`:
    - Lines 324-339: MockBackend.send_ping
    - Lines 611-633: RealBackend.send_ping

- **Skeleton ref**:
  - `src/handlers.odin`:
    - Lines 152-156: handle_ping proc (TODO comments)
    - Lines 575: PING dispatch case in dispatch_command
  - `src/replies.odin`:
    - Lines 321-325: send_pong_reply proc (TODO comments)
  - `src/message.odin`:
    - Lines 110-140: message_format proc (formats Message → IRC string)
    - Line 132: Empty trailing parameter omits ` :<trailing>` section

- **Edge cases**:
  - **PING with whitespace token**: `PING " "\r\n` → `PONG localhost : \r\n` (preserves whitespace)
  - **Multiple PINGs in sequence**: Each processed independently, no state leakage
  - **PING before registration**: Not tested (out of scope — assumes registered client)
  - **Token with special characters**: Any string is valid (no validation)

---

### PONG — Client Keepalive Response (No-op in MVP)

- **Input bytes**: `PONG [<token>]\r\n`
  - Example: `PONG anything\r\n`

- **Behavior**:
  - Server parses PONG command from client
  - Ignores token (no validation or processing)
  - No response sent to client
  - No error sent to client
  - Future use: Could track client responsiveness for timeout detection

- **Output**:
  - None — complete no-op
  - No state changes
  - No responses

- **State changes**:
  - None — PONG is ignored in MVP

- **Test ref**:
  - `features/keepalive.feature`:
    - Lines 30-32: Client sends PONG → no error received
  - `tests/steps/keepalive_steps.py`:
    - Lines 22-25: client_sends_pong step
    - Lines 28-40: client_should_not_receive_error step
    - Verifies no error codes (4xx, 5xx) returned
  - `tests/mock_irc_server.py`:
    - Lines 284-294: process_pong (returns None)
  - `tests/server_backend.py`:
    - Lines 341-352: MockBackend.send_pong (returns empty list)
    - Lines 635-653: RealBackend.send_pong (returns empty list)

- **Skeleton ref**:
  - `src/handlers.odin`:
    - Lines 556-559: handle_pong proc (TODO: no-op comment)
    - Lines 576: PONG dispatch case in dispatch_command

- **Edge cases**:
  - **Client PONG with any token**: All tokens ignored (no validation)
  - **Client PONG without token**: Allowed (same as with token — no-op)
  - **Multiple PONGs**: All ignored independently

---

## Message Format Alignment — Keepalive Feature

### PONG with Token Format
- **Mock produces**: `f"PONG localhost :{token}\r\n"` (line 280, mock_irc_server.py)
- **Odin produces**: `message_format(&pong_msg)` where:
  - `pong_msg.command = "PONG"`
  - `pong_msg.params = ["localhost"]`
  - `pong_msg.trailing = token` (if non-empty)
  - `message_format` produces `PONG localhost :<token>\r\n` (line 110-140, message.odin)
- **Alignment**: ✅ ALIGNED — Both produce `PONG localhost :<token>\r\n`

### PONG without Token Format
- **Mock produces**: `f"PONG localhost\r\n"` (line 282, mock_irc_server.py)
- **Odin produces**: `message_format(&pong_msg)` where:
  - `pong_msg.command = "PONG"`
  - `pong_msg.params = ["localhost"]`
  - `pong_msg.trailing = ""` (empty string)
  - `message_format` omits ` :<trailing>` when `len(message.trailing) == 0` (line 132, message.odin)
- **Alignment**: ✅ ALIGNED — Both produce `PONG localhost\r\n` (no colon)

---

## ServerBackend Interface Status — Keepalive Feature

### Current State

- **ServerBackend base class** (server_backend.py, lines 119-141):
  - Has: `send_ping`, `send_pong`
  - Status: ✅ COMPLETE — All methods defined

- **MockBackend** (server_backend.py, lines 324-352):
  - Has: `send_ping` (lines 324-339), `send_pong` (lines 341-352)
  - Status: ✅ COMPLETE — All keepalive methods implemented

- **RealBackend** (server_backend.py, lines 611-653):
  - Has: `send_ping` (lines 611-633), `send_pong` (lines 635-653)
  - Status: ✅ COMPLETE — All keepalive methods implemented

### No Gaps for S6
- All required backend methods are implemented
- Integration tests can run immediately with `--real-server` flag
- No multi-client notification needed (PONG is point-to-point)

---

## Conflict Analysis Summary — Keepalive Feature

All clauses are **aligned** — Python tests and Odin skeleton are compatible:

- **PING command**: Tests expect token echoing with conditional formatting (colon vs no colon). Skeleton provides `handle_ping` with TODOs covering both paths.
- **PONG command**: Tests expect no-op behavior (no response, no error). Skeleton provides `handle_pong` with no-op TODO.
- **Message formats**: Tests expect exact byte sequences. Skeleton uses `message_format` (proven in Connection/Channels/Messaging) which handles empty trailing parameters correctly.
- **Server hostname**: Tests hardcode "localhost", skeleton TODOs mention "localhost" explicitly.
- **State management**: Tests expect stateless behavior, skeleton has no state tracking in procs.

**No gaps identified**: ServerBackend interface complete for S6 — both MockBackend and RealBackend have full implementations.

No conflicts detected. Contract is ready for Stage 5 (Implementation).

---

## Implementation Checklist (Stage 5) — Keepalive Feature

When implementing Odin procs, ensure compliance with:

- [ ] PING extracts token from message.params[0] (empty string if no params)
- [ ] PING calls send_pong_reply with token (may be empty string)
- [ ] send_pong_reply builds Message with command="PONG", params=["localhost"], trailing=token
- [ ] send_pong_reply formats via message_format (handles empty trailing correctly)
- [ ] send_pong_reply sends via client_send
- [ ] PONG with token format is `PONG localhost :<token>\r\n`
- [ ] PONG without token format is `PONG localhost\r\n` (no colon)
- [ ] handle_pong is intentionally empty (no-op with comment)
- [ ] PONG dispatch routes to handle_pong (already done in S3)
- [ ] No string cloning needed (token is transient, not stored)
- [ ] No error cases — PING always succeeds
- [ ] No state changes — PING/PONG is stateless

---

**Contract Status**: ✅ AGREED — Ready for Stage 5 Implementation

**Signed**: Stage 4 Agent (Contract Agreement)
**Date**: 2026-02-10 (Keepalive feature appended)
---

## Disconnection

### QUIT — Graceful Client Disconnect

- **Input bytes**: `QUIT [:<reason>]\r\n`
  - Example (with reason): `QUIT :Going to lunch\r\n`
  - Example (no reason): `QUIT\r\n`
  - Reason is optional trailing parameter

- **Behavior**:
  - Server parses QUIT command from client
  - Extract optional reason from message.trailing (if present)
  - If no reason provided → use default "Client Quit"
  - Send ERROR message to quitting client: `ERROR :Closing Link: localhost (<reason>)\r\n`
  - Collect all channels the client is in via server_remove_client_from_channels
  - For each channel:
    - Remove client from channel.members
    - If channel becomes empty → destroy channel and remove from server.channels
  - Collect unique set of peers across all channels (deduplicate)
  - Format QUIT message: `:<nick>!<nick>@localhost QUIT :<reason>\r\n`
  - Broadcast QUIT to each unique peer (exclude quitting client)
  - Mark connection for closure (actual close happens in server_handle_client)
  - If client not registered (no nickname) → send ERROR only, no broadcast

- **Output (success — quitter receives)**:
  - **ERROR message**: `ERROR :Closing Link: localhost (<reason>)\r\n`
  - Example (with reason): `ERROR :Closing Link: localhost (Going to lunch)\r\n`
  - Example (default): `ERROR :Closing Link: localhost (Client Quit)\r\n`
  - Format: command = `ERROR`, no prefix, trailing = "Closing Link: localhost (<reason>)"
  - Sent BEFORE connection closes

- **Output (success — peers receive)**:
  - **QUIT broadcast**: `:<nick>!<nick>@localhost QUIT :<reason>\r\n`
  - Example: `:alice!alice@localhost QUIT :Going to lunch\r\n`
  - Format: prefix = `nick!nick@localhost`, command = `QUIT`, trailing = reason
  - Sent to unique set of peers across ALL channels client was in
  - Deduplication: If alice and bob share multiple channels, bob receives exactly 1 QUIT
  - Each peer receives QUIT ONCE, regardless of number of shared channels

- **Output (pre-registration QUIT)**:
  - **Quitter receives**: `ERROR :Closing Link: localhost (<reason>)\r\n`
  - **Peers receive**: Nothing (client has no nickname, not in any channels)
  - Condition: Client sent QUIT before completing NICK+USER registration

- **State changes**:
  - Success path:
    - `client.channels`: All channels cleared
    - `channel.members[client]`: Removed from all channels
    - `server.channels[channel_name]`: Deleted if channel becomes empty
    - Connection marked for closure
  - Pre-registration path:
    - No channel cleanup (client not in channels)
    - Connection marked for closure

- **Test ref**:
  - `features/disconnection.feature`:
    - Lines 12-18: QUIT with custom message
    - Lines 20-26: QUIT without message (default "Client Quit")
    - Lines 28-35: Multi-channel deduplication (alice in #test and #lobby)
    - Lines 37-40: Channel destruction when last user quits
    - Lines 42-47: Pre-registration QUIT (no broadcast)
  - `tests/steps/disconnection_steps.py`:
    - Lines 15-17: client_sends_quit_with_reason step
    - Lines 21-23: client_sends_quit_no_reason step
    - Lines 33-35: connection_should_be_closed verification
    - Lines 39-41: channel_should_not_exist verification
    - Lines 45-49: no_quit_broadcast verification
  - `tests/mock_irc_server.py`:
    - Lines 363-427: process_quit (full QUIT logic)
    - Line 377: Default reason "Client Quit"
    - Line 380: ERROR format `f"ERROR :Closing Link: localhost ({quit_reason})\\r\\n"`
    - Line 398: QUIT format `f":{nick}!{nick}@localhost QUIT :{quit_reason}\\r\\n"`
    - Lines 400-410: Peer collection and deduplication
    - Lines 412-418: Channel cleanup
  - `tests/server_backend.py`:
    - Lines 143-153: ServerBackend.send_quit interface
    - Lines 399-421: MockBackend.send_quit (feeds ERROR to quitter, QUIT to peers)
    - Lines 764-807: RealBackend.send_quit (implemented)

- **Skeleton ref**:
  - `src/handlers.odin`:
    - Lines 619-626: handle_quit proc (TODO comments)
    - Line 655: QUIT dispatch case in dispatch_command
  - `src/server.odin`:
    - Lines 435-442: server_remove_client_from_channels proc (TODO comments)
    - Lines 446-450: server_broadcast_quit proc (TODO comments)
  - `src/replies.odin`:
    - Lines 321-324: send_error_closing_link proc (TODO comments)

- **Edge cases**:
  - **QUIT with empty reason**: `QUIT :\r\n` → empty trailing treated as no reason, uses "Client Quit"
  - **Multiple channels**: Peer deduplication ensures each peer receives exactly 1 QUIT
  - **Last member quits**: Channel destroyed immediately
  - **QUIT before registration**: ERROR sent, no broadcast (client has no nickname/channels)
  - **Reason with `:` inside**: Trailing parameter can contain `:` (e.g., `:Reason: leaving now`)

---

### Abnormal Disconnection — TCP Connection Drop

- **Input trigger**: TCP connection closes unexpectedly (recv error or 0 bytes)
  - Not a command — detected in server_handle_client read loop
  - Called when recv_tcp returns error or 0 bytes

- **Behavior**:
  - Detect connection drop in server_handle_client read loop
  - Call handle_client_disconnect(server, client) (no message parameter)
  - Use default reason "Connection closed"
  - Do NOT send ERROR to client (connection already dropped)
  - Collect all channels the client is in via server_remove_client_from_channels
  - For each channel:
    - Remove client from channel.members
    - If channel becomes empty → destroy channel and remove from server.channels
  - Collect unique set of peers across all channels (deduplicate)
  - Format QUIT message: `:<nick>!<nick>@localhost QUIT :Connection closed\r\n`
  - Broadcast QUIT to each unique peer (exclude disconnected client)
  - Connection already closed (no explicit close needed)

- **Output (disconnected client receives)**:
  - None — connection already dropped, cannot send

- **Output (peers receive)**:
  - **QUIT broadcast**: `:<nick>!<nick>@localhost QUIT :Connection closed\r\n`
  - Example: `:alice!alice@localhost QUIT :Connection closed\r\n`
  - Format: prefix = `nick!nick@localhost`, command = `QUIT`, trailing = "Connection closed" (or similar substring containing "Connection")
  - Sent to unique set of peers across ALL channels client was in
  - Deduplication: Same as QUIT command

- **State changes**:
  - `client.channels`: All channels cleared
  - `channel.members[client]`: Removed from all channels
  - `server.channels[channel_name]`: Deleted if channel becomes empty
  - Connection already closed (no additional action)

- **Test ref**:
  - `features/disconnection.feature`:
    - Lines 49-54: Abnormal disconnection (connection drop)
    - Line 52: Peers receive QUIT with "Connection" substring
    - Line 53: Client removed from all channels
  - `tests/steps/disconnection_steps.py`:
    - Lines 27-29: client_connection_drops step (simulate disconnect)
    - Lines 53-56: client_removed_from_all_channels verification
    - Lines 60-64: Message contains "Connection" verification
  - `tests/mock_irc_server.py`:
    - Lines 429-452: simulate_connection_drop (wraps process_quit)
    - Line 442: Reason "Connection closed"
    - Line 448: No ERROR sent (quitter_responses = None)
  - `tests/server_backend.py`:
    - Lines 155-164: ServerBackend.simulate_disconnect interface
    - Lines 423-439: MockBackend.simulate_disconnect (no ERROR to dropped client)
    - Lines 809-837: RealBackend.simulate_disconnect (closes socket, polls peers)

- **Skeleton ref**:
  - `src/handlers.odin`:
    - Lines 629-636: handle_client_disconnect proc (TODO comments)
    - Explicit TODO: "Do NOT send ERROR (connection already dropped)"
  - `src/server.odin`:
    - Line 141: server_handle_client calls handle_client_disconnect on recv error/EOF

- **Edge cases**:
  - **Client drops mid-command**: Partial message discarded, disconnect handled gracefully
  - **Multiple channels**: Same deduplication logic as QUIT command
  - **Empty channels**: Destroyed immediately after client removed
  - **Pre-registration disconnect**: Same as QUIT — no broadcast if no nickname

---

## Message Format Alignment — Disconnection Feature

### ERROR Message Format
- **Mock produces**: `f"ERROR :Closing Link: localhost ({quit_reason})\\r\\n"` (line 380, mock_irc_server.py)
- **Odin produces**: `send_error_closing_link(client, reason)` where:
  - Format: `ERROR :Closing Link: localhost (<reason>)\r\n`
  - No prefix (ERROR is server message, not user message)
  - Trailing parameter contains full "Closing Link: localhost (<reason>)" text
- **Alignment**: ✅ ALIGNED — Both produce `ERROR :Closing Link: localhost (<reason>)\r\n`

### QUIT Broadcast Format
- **Mock produces**: `f":{nick}!{nick}@localhost QUIT :{quit_reason}\\r\\n"` (line 398, mock_irc_server.py)
- **Odin produces**: `server_broadcast_quit(server, client, channels, reason)` where:
  - Prefix: `nick!nick@localhost`
  - Command: `QUIT`
  - Trailing: reason
  - Format via message_format: `:<prefix> QUIT :<reason>\r\n`
- **Alignment**: ✅ ALIGNED — Both produce `:<nick>!<nick>@localhost QUIT :<reason>\r\n`

### Deduplication Logic
- **Mock algorithm** (lines 400-410, mock_irc_server.py):
  - Iterate all channels in server.channels
  - If client is member, add all OTHER members to peers set
  - Set automatically deduplicates
  - Send QUIT once per peer in set
- **Odin algorithm** (skeleton TODOs in server_broadcast_quit):
  - TODO: "Collect unique set of peers across all channels"
  - TODO: "Send formatted QUIT to each unique peer (exclude quitting client)"
  - Implementation will use map[^Client]bool for deduplication
- **Alignment**: ✅ ALIGNED — Both use set/map for uniqueness

---

## ServerBackend Interface Status — Disconnection Feature

### Current State

- **ServerBackend base class** (server_backend.py, lines 143-186):
  - Has: `send_quit`, `simulate_disconnect`, `is_connection_closed`, `channel_exists`
  - Status: ✅ COMPLETE — All methods defined

- **MockBackend** (server_backend.py, lines 399-461):
  - Has: `send_quit` (lines 399-421), `simulate_disconnect` (lines 423-439), `is_connection_closed` (lines 441-450), `channel_exists` (lines 452-461)
  - Status: ✅ COMPLETE — All disconnection methods implemented

- **RealBackend** (server_backend.py, lines 764-865):
  - Has: `send_quit` (lines 764-807), `simulate_disconnect` (lines 809-837), `is_connection_closed` (lines 839-849), `channel_exists` (lines 851-865)
  - Status: ✅ COMPLETE — All disconnection methods implemented

### No Gaps for S6
- All required backend methods are implemented
- Integration tests can run immediately with `--real-server` flag
- Multi-client polling already implemented in RealBackend (reuses send_join/send_part pattern)

---

## Conflict Analysis Summary — Disconnection Feature

All clauses are **aligned** — Python tests and Odin skeleton are compatible:

- **QUIT command**: Tests expect reason extraction (with default), ERROR sending, QUIT broadcasting, channel cleanup, deduplication. Skeleton provides `handle_quit`, `server_remove_client_from_channels`, `server_broadcast_quit`, `send_error_closing_link` with matching TODOs.
- **Abnormal disconnect**: Tests expect separate handling (no ERROR), same cleanup logic. Skeleton provides `handle_client_disconnect` with explicit "Do NOT send ERROR" TODO.
- **Message formats**: Tests expect exact byte sequences. Skeleton TODOs describe matching formats.
- **Deduplication**: Tests verify each peer receives exactly 1 QUIT across multiple channels. Skeleton TODO explicitly declares "unique set of peers".
- **Channel destruction**: Tests verify empty channels destroyed. Skeleton TODO in `server_remove_client_from_channels` declares "destroy it and remove from server.channels".
- **Pre-registration QUIT**: Tests expect ERROR only (no broadcast). Skeleton implicitly handles via empty channel list (no channels → no peers → no broadcast).
- **Default reasons**: Tests use "Client Quit" for QUIT, "Connection closed" for abnormal. Skeleton TODOs mention both defaults explicitly.

**No gaps identified**: ServerBackend interface complete for S6 — both MockBackend and RealBackend have full implementations.

No conflicts detected. Contract is ready for Stage 5 (Implementation).

---

## Implementation Checklist (Stage 5) — Disconnection Feature

When implementing Odin procs, ensure compliance with:

- [ ] handle_quit extracts reason from message.trailing (default "Client Quit" if empty)
- [ ] handle_quit calls send_error_closing_link(client, reason) FIRST
- [ ] send_error_closing_link formats `ERROR :Closing Link: localhost (<reason>)\r\n`
- [ ] send_error_closing_link sends to client socket (no prefix, just "ERROR" command)
- [ ] handle_quit calls server_remove_client_from_channels(server, client) → returns channel list
- [ ] server_remove_client_from_channels iterates client.channels map
- [ ] server_remove_client_from_channels removes client from each channel.members
- [ ] server_remove_client_from_channels destroys empty channels (channel_destroy + delete from server.channels)
- [ ] server_remove_client_from_channels returns [dynamic]string of channel names (caller must delete)
- [ ] server_remove_client_from_channels clears client.channels map
- [ ] handle_quit calls server_broadcast_quit(server, client, channels, reason)
- [ ] server_broadcast_quit collects unique peers across all channels (use map[^Client]bool)
- [ ] server_broadcast_quit formats QUIT message: `:<nick>!<nick>@localhost QUIT :<reason>\r\n`
- [ ] server_broadcast_quit sends to each unique peer via client_send (exclude quitting client)
- [ ] handle_quit marks connection for closure (set flag or let read loop handle)
- [ ] handle_client_disconnect uses reason "Connection closed"
- [ ] handle_client_disconnect does NOT call send_error_closing_link (connection already dropped)
- [ ] handle_client_disconnect calls server_remove_client_from_channels (same as QUIT)
- [ ] handle_client_disconnect calls server_broadcast_quit (same as QUIT)
- [ ] server_handle_client calls handle_client_disconnect when recv_tcp returns error or 0 bytes
- [ ] Pre-registration QUIT sends ERROR but no broadcast (empty channel list → no peers)
- [ ] Deduplication ensures each peer receives exactly 1 QUIT across multiple channels
- [ ] Empty channels destroyed immediately after last member removed
- [ ] QUIT broadcast format is `:<nick>!<nick>@localhost QUIT :<reason>\r\n`
- [ ] ERROR format is `ERROR :Closing Link: localhost (<reason>)\r\n`
- [ ] Default reason "Client Quit" for QUIT command
- [ ] Default reason "Connection closed" for abnormal disconnect

---

**Contract Status**: ✅ AGREED — Ready for Stage 5 Implementation

**Signed**: Stage 4 Agent (Contract Agreement)
**Date**: 2026-02-11 (Disconnection feature appended)

---

## Race Condition Fix — Mutex Discipline

### Clause C1-G5: handle_privmsg user-to-user path

- `handle_privmsg` user-to-user path (handlers.odin, the `else` branch starting around line 250) MUST hold `clients_mutex` for the ENTIRE operation: nickname lookup + message formatting + `client_send`
- The lock must be acquired BEFORE the nickname lookup and released AFTER `client_send` completes
- This matches the pattern already used by the channel path (lines 221-249)
- Implementation: Add `sync.mutex_lock` / `defer sync.mutex_unlock` around the entire user path block, then do a direct `server.nicknames[target]` lookup instead of calling `server_find_client_by_nickname`

### Clause C2-G5: server_find_client_by_nickname removal or documentation

- `server_find_client_by_nickname` is UNSAFE to call without the caller already holding `clients_mutex`
- Two options (S5 decides):
  - **Option A (preferred)**: Remove the function entirely. The only caller (`handle_privmsg`) will do a direct map lookup under its own lock
  - **Option B**: Keep the function but remove its internal locking, document it as requiring caller to hold mutex
- If Option A is chosen, the existing unit tests (`test_server_find_client_by_nickname_found`, `test_server_find_client_by_nickname_not_found`) must be removed or adapted
- If unit tests for the user-to-user PRIVMSG path need to verify nickname lookup, they should test the handle_privmsg behavior directly

### Clause C3-G6: server_broadcast_quit full lock scope

- `server_broadcast_quit` MUST hold `clients_mutex` for the ENTIRE operation: peer collection + message formatting + send loop
- Current code locks at line 608, unlocks at line 622 (collection only) — this must extend through line 637 (end of send loop)
- Move `sync.mutex_unlock` from line 622 to after the send loop (or use `defer` at the top)
- Message formatting (lines 625-632) happens under lock — this is acceptable for correctness (same pattern as handle_join/handle_part)
- The send loop (lines 635-637) happens under lock — each `client_send` is a socket write, brief enough for MVP

### Clause C4-General: No pointer escape after mutex release

- **Invariant**: No proc may return a `^Client` pointer from a mutex-protected lookup unless the caller is documented as holding the mutex
- Any new proc that looks up clients/nicknames MUST either:
  1. Complete all operations on the pointer within the lock scope, OR
  2. Be documented with "Caller must hold clients_mutex" (like `server_broadcast_to_channel`)
- This is a **design rule** for future development, not a code change

---

**Contract Status**: ✅ AGREED — Ready for Stage 5 Implementation (Race Fix)

**Signed**: Stage 4 Agent (Contract Agreement)
**Date**: 2026-02-12 (Race fix appended)
