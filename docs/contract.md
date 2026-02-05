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
