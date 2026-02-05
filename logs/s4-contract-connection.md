# Stage 4 Contract Analysis Log — Connection Feature

**Agent**: Stage 4 Contract Agreement
**Feature**: Connection (Client Registration)
**Date**: 2026-02-05
**Status**: ALIGNED — No conflicts detected

---

## Clause Analysis

### Clause 1: NICK Command #contract/clause

**Test expects**:
- Input: `NICK <nickname>\r\n`
- Output (success, no USER yet): Silent acknowledgment, state → HaveNick
- Output (success, after USER): Welcome sequence (001-004)
- Output (error empty): `:server 431 * :No nickname given\r\n`
- Output (error format): `:server 432 * <nickname> :Erroneous nickname\r\n`
- Output (error in use): `:server 433 * <nickname> :Nickname is already in use\r\n`
- Validation: Empty check, length ≤16, no digit prefix, no spaces, uniqueness check

**Skeleton provides**:
- `handle_nick()` proc in `src/handlers.odin` (line 5)
- `validate_nickname()` proc in `src/validation.odin` (line 13)
- `MAX_NICKNAME_LENGTH :: 16` constant in `src/validation.odin` (line 4)
- `send_err_nonicknamegiven()` in `src/replies.odin` (line 41)
- `send_err_erroneusnickname()` in `src/replies.odin` (line 45)
- `send_err_nicknameinuse()` in `src/replies.odin` (line 50)
- `server_register_nickname()` in `src/server.odin` (line 46)
- `client_set_nickname()` in `src/client.odin` (line 38)
- `RegistrationState` enum in `src/client.odin` (lines 7-12)

**Status**: ✅ aligned

**Conflict detail**: None

**Resolution**: Implement `handle_nick()` with full validation logic:
1. Parse nickname from message
2. Call `validate_nickname()` — check empty, length, digit prefix, spaces
3. Call `server_register_nickname()` — check uniqueness
4. On error, send appropriate ERR reply with `*` as target
5. On success, call `client_set_nickname()` and update registration state
6. If `client.registration == HaveUser`, transition to Registered and call `send_welcome()`

---

### Clause 2: USER Command #contract/clause

**Test expects**:
- Input: `USER <username> <mode> <unused> :<realname>\r\n`
- Output (success, no NICK yet): Silent acknowledgment, state → HaveUser
- Output (success, after NICK): Welcome sequence (001-004)
- Output (error params): `:server 461 * USER :Not enough parameters\r\n`
- Output (error registered): `:server 462 <nickname> :You may not reregister\r\n`
- Validation: Parameter count ≥4, not already registered

**Skeleton provides**:
- `handle_user()` proc in `src/handlers.odin` (line 11)
- `validate_user_params()` proc in `src/validation.odin` (line 19)
- `send_err_needmoreparams()` in `src/replies.odin` (line 56)
- `send_err_alreadyregistred()` in `src/replies.odin` (line 61)
- `client_set_userinfo()` in `src/client.odin` (line 43)
- `client_is_registered()` in `src/client.odin` (line 48)
- `RegistrationState` enum in `src/client.odin` (lines 7-12)

**Status**: ✅ aligned

**Conflict detail**: None

**Resolution**: Implement `handle_user()` with validation logic:
1. Check if `client_is_registered()` — if true, send ERR_ALREADYREGISTRED (462)
2. Parse username, mode, unused, realname from message
3. Call `validate_user_params()` — check count ≥4
4. On param error, send ERR_NEEDMOREPARAMS (461) with `*` as target
5. On success, call `client_set_userinfo()` and update registration state
6. If `client.registration == HaveNick`, transition to Registered and call `send_welcome()`

---

### Clause 3: Registration Sequence #contract/clause

**Test expects**:
- Input: NICK + USER in either order
- Output: Welcome sequence (4 replies) sent after BOTH commands complete:
  1. `:server 001 <nickname> :Welcome\r\n`
  2. `:server 002 <nickname> :Your host\r\n`
  3. `:server 003 <nickname> :Created\r\n`
  4. `:server 004 <nickname> :Server info\r\n`
- State: Transition to Registered after second command

**Skeleton provides**:
- `send_welcome()` orchestrator in `src/replies.odin` (line 16)
- `send_rpl_welcome()` (001) in `src/replies.odin` (line 21)
- `send_rpl_yourhost()` (002) in `src/replies.odin` (line 26)
- `send_rpl_created()` (003) in `src/replies.odin` (line 31)
- `send_rpl_myinfo()` (004) in `src/replies.odin` (line 36)
- `RegistrationState` enum tracks partial states: HaveNick, HaveUser

**Status**: ✅ aligned

**Conflict detail**: None

**Resolution**: Implement state machine in both `handle_nick()` and `handle_user()`:
1. After successful NICK: Check if `client.registration == HaveUser` → call `send_welcome()`
2. After successful USER: Check if `client.registration == HaveNick` → call `send_welcome()`
3. `send_welcome()` must call all 4 RPL functions in order (001 → 002 → 003 → 004)
4. Update `client.registration = Registered` before sending welcome sequence

---

### Clause 4: Message Format #contract/format

**Test expects**:
- Commands: `COMMAND [params] [:<trailing>]\r\n`
- Replies: `:<server> <code> <target> [params] :<trailing>\r\n`
- CRLF termination on ALL messages
- Trailing parameter with `:` prefix for multi-word values

**Skeleton provides**:
- `Message` struct in `src/message.odin` (lines 5-10)
- `message_parse()` in `src/message.odin` (line 13)
- `message_format()` in `src/message.odin` (line 23)
- `format_reply()` in `src/replies.odin` (line 67)
- `client_send()` in `src/client.odin` (line 53)
- `client_send_reply()` in `src/client.odin` (line 58)

**Status**: ✅ aligned

**Conflict detail**: None

**Resolution**: Implement IRC protocol parsing:
1. `message_parse()` must correctly extract prefix, command, params, trailing
2. `format_reply()` must produce exact format: `:<server> <code> <target> :<trailing>\r\n`
3. All sends via `client_send()` must append `\r\n` if not present
4. Trailing parameter (after `:`) can contain spaces

---

### Clause 5: Validation Rules #contract/validation

**Test expects**:
- Nickname: Not empty, ≤16 chars, no digit prefix, no spaces
- USER params: Count ≥4
- Uniqueness: NICK must check server.nicknames map

**Skeleton provides**:
- `validate_nickname()` in `src/validation.odin` (line 13)
- `validate_user_params()` in `src/validation.odin` (line 19)
- `MAX_NICKNAME_LENGTH :: 16` constant
- `server.nicknames` map in `src/server.odin` (line 13)

**Status**: ✅ aligned

**Conflict detail**: None

**Resolution**: Implement validation functions:
1. `validate_nickname()` checks:
   - `len(nickname) > 0` — return false if empty
   - `len(nickname) <= MAX_NICKNAME_LENGTH` — return false if too long
   - `!is_digit(nickname[0])` — return false if starts with digit
   - `!contains_space(nickname)` — return false if has spaces
2. `validate_user_params()` checks:
   - `len(params) >= 4` — return false if insufficient

---

### Clause 6: Error Reply Format #contract/format

**Test expects**:
- Use `*` as target when client has no nickname
- Use `<nickname>` as target when client has nickname
- Include attempted nickname in ERR_NICKNAMEINUSE and ERR_ERRONEUSNICKNAME
- Include command name in ERR_NEEDMOREPARAMS

**Skeleton provides**:
- Error reply procs with `client` parameter (can check `client.nickname`)
- `send_err_erroneusnickname()` takes `nickname` parameter
- `send_err_nicknameinuse()` takes `nickname` parameter
- `send_err_needmoreparams()` takes `command` parameter

**Status**: ✅ aligned

**Conflict detail**: None

**Resolution**: Implement error reply formatting:
1. Check if `client.nickname` is empty → use `*` as target
2. Check if `client.nickname` is set → use `client.nickname` as target
3. ERR_NICKNAMEINUSE format: `:server 433 * <attempted_nickname> :Nickname is already in use\r\n`
4. ERR_ERRONEUSNICKNAME format: `:server 432 * <attempted_nickname> :Erroneous nickname\r\n`
5. ERR_NEEDMOREPARAMS format: `:server 461 * <command> :Not enough parameters\r\n`
6. ERR_NONICKNAMEGIVEN format: `:server 431 * :No nickname given\r\n`
7. ERR_ALREADYREGISTRED format: `:server 462 <nickname> :You may not reregister\r\n`

---

## Cross-Reference Matrix

| Test File | Line | Expects | Skeleton File | Line | Provides |
|-----------|------|---------|---------------|------|----------|
| connection.feature | 11 | NICK command | handlers.odin | 5 | handle_nick |
| connection.feature | 12 | USER command | handlers.odin | 11 | handle_user |
| connection.feature | 13-16 | 4 RPL codes | replies.odin | 21-37 | RPL send procs |
| connection_steps.py | 109-114 | NICK errors | validation.odin | 13 | validate_nickname |
| connection_steps.py | 168-169 | Already reg check | client.odin | 48 | client_is_registered |
| connection_steps.py | 119-124 | Welcome sequence | replies.odin | 16 | send_welcome |
| irc_client.py | 33 | NICK format | message.odin | 13 | message_parse |
| irc_client.py | 44 | USER format | message.odin | 13 | message_parse |
| test_irc_client.py | 36 | NICK bytes | client.odin | 53 | client_send |
| test_irc_client.py | 46 | USER bytes | client.odin | 53 | client_send |

---

## Gap Analysis

### Gaps Found: NONE

All test expectations have corresponding skeleton procs. All skeleton procs have test coverage.

---

## Summary

**Total clauses analyzed**: 6 (NICK, USER, registration, format, validation, errors)
**Aligned**: 6
**Conflicts**: 0
**Gaps**: 0

**Conclusion**: Contract is complete and ready for Stage 5 (Odin Implementation). No protocol conflicts detected between Python tests and Odin skeleton.

---

**Agent**: Stage 4 Contract Agreement
**Next stage**: Stage 5 (Odin Implementation)
**Recommendation**: Proceed with TDD implementation — implement one proc at a time, run tests after each change
