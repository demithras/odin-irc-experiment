# S3 Architecture — Channels Feature
## Decision Log

### Decision 1: Create dedicated channel.odin file #arch/decision
- **Context**: Need to organize Channel struct and related operations. Connection feature put everything in existing files, but Channels introduces enough new concepts (Channel struct, lifecycle, membership) to warrant organization.
- **Options considered**:
  1. Add Channel to `server.odin` and operations to `handlers.odin` (follow Connection pattern)
  2. Create new `channel.odin` file for Channel-specific code
- **Chosen**: Option 2 — dedicated `channel.odin` file
- **Rationale**: Better separation of concerns. Channel has its own data structure (Channel struct) and lifecycle operations (create/destroy/add_member/remove_member). Keeps `server.odin` focused on server lifecycle and `handlers.odin` focused on command dispatch.
- **Odin reference**: `src/channel.odin::{Channel, channel_create, channel_destroy, channel_add_member, channel_remove_member, channel_is_member}`
- **Test reference**: BDD scenarios expect channels to be created automatically on JOIN, destroyed when empty after PART

---

### Decision 2: Channel members use map[^Client]bool #arch/decision
- **Context**: Need to track which clients are in a channel. Must support: fast membership check (for PART validation), iteration (for broadcasting JOIN/PART to all members), and removal.
- **Options considered**:
  1. `[dynamic]^Client` — array of client pointers
  2. `map[^Client]bool` — map with client pointer as key
  3. `map[string]^Client` — map with nickname as key
- **Chosen**: Option 2 — `map[^Client]bool`
- **Rationale**:
  - O(1) membership check vs O(n) for array
  - Pointer-based avoids nickname changes breaking membership (future-proof for NICK changes in channels)
  - bool value is idiomatic Odin "set" pattern (true means present, key deletion removes)
  - Easy iteration: `for member in channel.members`
- **Odin reference**: `src/channel.odin::Channel.members`
- **Test reference**: JOIN scenarios need to broadcast to existing members (iteration), PART needs to check membership (O(1) lookup)

---

### Decision 3: Reuse server.clients_mutex for channel operations #arch/decision
- **Context**: Channel operations (create/destroy/add member) modify shared server state. Need mutex protection.
- **Options considered**:
  1. Add `channels_mutex: sync.Mutex` to Server struct for fine-grained locking
  2. Reuse `server.clients_mutex` for all shared state modifications
- **Chosen**: Option 2 — reuse `clients_mutex`
- **Rationale**:
  - Simpler: one mutex for all shared server state (clients, nicknames, channels)
  - Lower risk of deadlocks (no lock ordering concerns)
  - Performance: for MVP with <100 users, single mutex has no measurable contention
  - Consistency: all server state mutations go through one lock
- **Odin reference**: `src/server.odin::Server.clients_mutex` (used in JOIN/PART handlers)
- **Test reference**: No explicit test for locking (correctness verified through concurrent BDD scenarios if added)

---

### Decision 4: Channel lifecycle — auto-create on JOIN, auto-destroy on last PART #arch/decision
- **Context**: IRC channels have implicit lifecycle: created when first user joins, destroyed when last user leaves (no persistence).
- **Options considered**:
  1. Explicit CREATE/DESTROY commands
  2. Auto-create on first JOIN, auto-destroy when empty
- **Chosen**: Option 2 — automatic lifecycle
- **Rationale**:
  - IRC protocol convention (channels are ephemeral)
  - S2 MockIRCServer already implements this behavior (auto-create on JOIN)
  - Simpler for clients (no separate CREATE step)
- **Odin reference**: `src/handlers.odin::handle_join` (checks if channel exists, creates if not), `src/handlers.odin::handle_part` (destroys channel if empty after removal)
- **Test reference**:
  - `Join creates new channel`: First JOIN to #newchan should succeed
  - `Part and remove empty channel`: After all clients PART, channel should not exist (implicit — next JOIN creates fresh)

---

### Decision 5: JOIN echo uses prefix format `:<nick>!<nick>@localhost` #arch/decision
- **Context**: JOIN confirmation is sent to joiner and all existing members. Must match IRC protocol format.
- **Options considered**:
  1. Numeric reply (like RPL_WELCOME)
  2. Raw message with prefix format `:<nick>!<nick>@localhost JOIN <channel>`
- **Chosen**: Option 2 — raw message with prefix
- **Rationale**:
  - IRC protocol standard for JOIN (RFC 1459)
  - S2 MockIRCServer returns this format
  - Different from numeric replies (no code, direct command echo)
- **Odin reference**: `src/handlers.odin::handle_join` (formats and sends JOIN echo)
- **Test reference**: All JOIN scenarios expect `:<nick>!<nick>@localhost JOIN <channel>` format
- **Implementation**: Use `message_format` helper to construct Message with prefix, then send

---

### Decision 6: NAMES reply uses sorted nicknames #arch/decision
- **Context**: RPL_NAMREPLY (353) must list all channel members. S2 mock returns sorted space-separated list.
- **Options considered**:
  1. Unsorted iteration order (map iteration is non-deterministic)
  2. Sorted alphabetically (deterministic)
- **Chosen**: Option 2 — sorted
- **Rationale**:
  - Deterministic output makes testing easier
  - S2 MockIRCServer already sorts nicknames
  - Matches common IRC server behavior (user expectation)
- **Odin reference**: `src/replies.odin::send_rpl_namreply` (collects nicknames, sorts, joins with space)
- **Test reference**: JOIN scenarios expect specific sorted order in RPL_NAMREPLY: `alice bob` not `bob alice`

---

### Decision 7: PART reason is optional #arch/decision
- **Context**: PART command format is `PART <channel> [:<reason>]`. Reason is optional.
- **Options considered**:
  1. Require reason (always include `:reason` in PART message)
  2. Make reason optional (omit if not provided)
- **Chosen**: Option 2 — optional reason
- **Rationale**:
  - IRC protocol allows optional reason (RFC 1459)
  - S2 scenarios test both cases: with reason and without
- **Odin reference**: `src/handlers.odin::handle_part` (checks if `message.trailing` present, includes in PART echo only if non-empty)
- **Test reference**:
  - `Part with reason`: `PART #test :Leaving now` → `:<nick>!<nick>@localhost PART #test :Leaving now`
  - `Part without reason`: `PART #test` → `:<nick>!<nick>@localhost PART #test`

---

### Decision 8: Add 4 new numeric reply constants #arch/decision
- **Context**: Channels feature needs error and info replies not present in Connection feature.
- **Options considered**:
  1. Hardcode numeric codes in handlers
  2. Add constants to `replies.odin` (like existing ERR_NICKNAMEINUSE)
- **Chosen**: Option 2 — constants in `replies.odin`
- **Rationale**: Consistency with existing pattern, readability, maintainability
- **Odin reference**: `src/replies.odin::{RPL_NAMREPLY, RPL_ENDOFNAMES, ERR_NOSUCHCHANNEL, ERR_NOTONCHANNEL}`
- **Test reference**: S2 protocol contract specifies numeric codes:
  - 353 (RPL_NAMREPLY): `# :server 353 <nick> = <channel> :<members>`
  - 366 (RPL_ENDOFNAMES): `:server 366 <nick> <channel> :End of /NAMES list`
  - 403 (ERR_NOSUCHCHANNEL): `:server 403 <nick> <channel> :No such channel`
  - 442 (ERR_NOTONCHANNEL): `:server 442 <nick> <channel> :You're not on that channel`

---

### Decision 9: Validate channel names must start with # #arch/decision
- **Context**: IRC channels must start with `#`. Invalid names should return ERR_NOSUCHCHANNEL (403).
- **Options considered**:
  1. No validation (accept any string)
  2. Validate in handler (inline check)
  3. Dedicated validation function (like `validate_nickname`)
- **Chosen**: Option 3 — `validate_channel_name` in `validation.odin`
- **Rationale**:
  - Consistency with existing validation pattern
  - Reusable (same validation for JOIN and PART)
  - Testable in isolation with `@(test)`
- **Odin reference**: `src/validation.odin::validate_channel_name`
- **Test reference**: S2 scenario "Join with invalid channel name" expects ERR_NOSUCHCHANNEL for `invalid` (no #)

---

### Decision 10: broadcast_to_channel excludes sender optionally #arch/decision
- **Context**: JOIN sends echo to all members (including joiner). PART sends echo to all members (including leaver). Need way to broadcast to channel with optional exclusion.
- **Options considered**:
  1. Two functions: `broadcast_to_channel` and `broadcast_to_channel_except`
  2. Single function with optional exclude parameter
- **Chosen**: Option 2 — single function with `exclude: ^Client = nil`
- **Rationale**:
  - Odin supports default parameters (nil means no exclusion)
  - Simpler API (one function for both cases)
  - Existing stub already has this signature: `server_broadcast_to_channel :: proc(server: ^Server, channel: string, message: string, exclude: ^Client = nil)`
- **Odin reference**: `src/handlers.odin::server_broadcast_to_channel`
- **Test reference**:
  - JOIN: send to all including joiner (exclude = nil)
  - PART: send to all including leaver (exclude = nil)
  - Future PRIVMSG might use exclude = sender

---

## Architecture Summary

### New file: `src/channel.odin`
- `Channel` struct with `name: string`, `members: map[^Client]bool`
- `channel_create :: proc(name: string) -> ^Channel`
- `channel_destroy :: proc(channel: ^Channel)`
- `channel_add_member :: proc(channel: ^Channel, client: ^Client)`
- `channel_remove_member :: proc(channel: ^Channel, client: ^Client) -> bool` (returns true if channel now empty)
- `channel_is_member :: proc(channel: ^Channel, client: ^Client) -> bool`
- Unit tests with `@(test)`

### Extended: `src/server.odin`
- Add `channels: map[string]^Channel` field to Server struct
- Initialize in `server_create` with `make(map[string]^Channel)`
- Cleanup in `server_destroy` (iterate, destroy each channel, delete map)

### Filled stubs: `src/handlers.odin`
- `handle_join` — validate channel name, create if needed, add member, send JOIN echo + NAMES
- `handle_part` — validate exists + membership, remove member, send PART echo, destroy if empty
- `server_broadcast_to_channel` — iterate channel members, send to each (skip exclude if set)

### New replies: `src/replies.odin`
- Constants: `RPL_NAMREPLY :: 353`, `RPL_ENDOFNAMES :: 366`, `ERR_NOSUCHCHANNEL :: 403`, `ERR_NOTONCHANNEL :: 442`
- `send_rpl_namreply :: proc(server: ^Server, client: ^Client, channel: ^Channel)`
- `send_rpl_endofnames :: proc(server: ^Server, client: ^Client, channel_name: string)`
- `send_err_nosuchchannel :: proc(server: ^Server, client: ^Client, channel_name: string)`
- `send_err_notonchannel :: proc(server: ^Server, client: ^Client, channel_name: string)`

### New validation: `src/validation.odin`
- `validate_channel_name :: proc(name: string) -> bool` — check starts with `#`
- Unit test with `@(test)`

---

## Next Stage (S4 Contract)
Will define exact message formats and test data structures for Python-Odin protocol agreement. This architecture provides all the building blocks S4 will need.
