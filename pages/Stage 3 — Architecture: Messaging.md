- **status**:: #complete
- **agent**:: Claude Sonnet 4.5
- **stage**:: S3 Architecture
- **feature**:: Messaging (PRIVMSG)
- **hypothesis**:: [[H1 — Idiomatic Odin]]
- **input**:: [[features/messaging.feature]], existing Odin codebase
- **output**:: Skeleton procs in [[src/handlers.odin]], [[src/server.odin]], [[src/replies.odin]]
- **decision-log**:: [[Log — S3 Architecture: Messaging]]
- **verification**::
	- `odin check src/` → ✅ No compilation errors
	- `odin test src/` → ✅ 37 tests pass (no regressions)
	- Visual inspection → ✅ All proc bodies contain ONLY TODO comments

## Summary

Designed Odin skeleton code for PRIVMSG functionality. This enables both channel broadcasts and direct user-to-user messaging.

### Architectural Additions

#### Command Handler
- **`handle_privmsg`** in [[src/handlers.odin]]
	- Validates recipient and message text
	- Distinguishes channel targets (start with #) from user targets
	- Channel path: membership verification, broadcast to members (exclude sender)
	- User path: nickname lookup, direct message delivery
	- Error handling: 401, 403, 404, 411, 412

#### Server Helper
- **`server_find_client_by_nickname`** in [[src/server.odin]]
	- Looks up client by nickname in `server.nicknames` map
	- Returns `(^Client, bool)` for safe optional access
	- Symmetric with existing `server_register_nickname`

#### Error Reply Functions
- **`send_err_nosuchnick`** (401) — target user not found
- **`send_err_cannotsendtochan`** (404) — not member of target channel
- **`send_err_norecipient`** (411) — PRIVMSG with no recipient
- **`send_err_notexttosend`** (412) — PRIVMSG with no message text
- **Note**: `send_err_nosuchchannel` (403) already exists from [[Stage 6 — Integration: Channels]]

### Design Decisions

See [[Log — S3 Architecture: Messaging]] for full architectural decision records:

1. **Handler placement** — Added to `handlers.odin` (all handlers centralized)
2. **Target discrimination** — Check first char: '#' = channel, else = user
3. **User lookup** — New helper `server_find_client_by_nickname` for clean abstraction
4. **Membership verification** — Check `channel.members` (source of truth)
5. **Message relay format** — Use `message_format()` for consistency with JOIN/PART
6. **Error replies** — All in `replies.odin` (centralized error handling)
7. **No echo to sender** — Use `exclude` parameter for channels, implicit for user messages

### Command Dispatch

Updated `dispatch_command` in [[src/handlers.odin]] — PRIVMSG case already existed as stub (line 280), now has full skeleton.

### Skeleton Verification

**CRITICAL CONSTRAINT MET**: All proc bodies contain ONLY TODO comments. No implementation logic. This ensures [[Stage 5 — Implementation: Messaging]] drives implementation through strict TDD.

Example (handle_privmsg):
```odin
handle_privmsg :: proc(server: ^Server, client: ^Client, message: ^Message) {
    // TODO: Validate message has recipient (param[0])
    // TODO: Validate message has text (param[1] or trailing)
    // TODO: Extract target from params[0]
    // ...
}
```

### Next Stage

[[Stage 4 — Contract: Messaging]] will verify skeleton completeness and document the protocol agreement between Python BDD tests and Odin implementation.
