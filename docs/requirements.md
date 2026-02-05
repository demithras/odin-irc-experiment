# IRC Server Requirements — MVP

## Scope

This is a minimum viable IRC server implementation in Odin. The server provides the absolute minimum functionality required for real IRC clients to connect, register, join channels, exchange messages, and disconnect.

### What This Server Does
- Accept TCP connections from IRC clients on a configurable port (default 6667)
- Handle client registration (NICK/USER handshake)
- Manage channels (creation via JOIN, message routing within channels)
- Route PRIVMSG between users in the same channel
- Handle graceful disconnection (QUIT, PART)
- Respond to PING with PONG for keepalive
- Send essential numeric replies to confirm operations

### What This Server Does NOT Do
- Server-to-server linking (single-server only)
- Persistent state (all data lost on restart)
- TLS/SSL connections
- Authentication services (NickServ, ChanServ)
- User modes beyond connection registration
- Channel modes (no +o, +v, +m, +i, etc.)
- Channel operator commands (KICK, BAN, MODE)
- TOPIC management
- WHO/WHOIS queries
- DCC (Direct Client-to-Client)
- CTCP (Client-To-Client Protocol)
- OPER/server operator privileges
- INVITE-only channels or channel keys
- Message history or logging

## Supported Commands

### NICK — Set Nickname

**Syntax:** `NICK <nickname>`

**Behavior:**
- First NICK command during registration: sets the user's nickname
- If nickname is already in use: send ERR_NICKNAMEINUSE (433)
- If nickname is invalid (empty, contains spaces, too long): send ERR_ERRONEUSNICKNAME (432)
- Maximum nickname length: 9 characters (RFC 1459 minimum requirement)
- Valid characters: `[a-zA-Z0-9_-]` (letters, digits, underscore, hyphen)
- Must start with a letter
- Subsequent NICK commands (nick changes): update nickname and notify all channels the user is in

**Responses:**
- Success: No immediate reply (registration continues if USER also received)
- Failure: ERR_NICKNAMEINUSE (433) or ERR_ERRONEUSNICKNAME (432)

**Edge Cases:**
- NICK before USER: allowed, registration completes when both received
- NICK with no argument: send ERR_NONICKNAMEGIVEN (431)
- NICK change while in channels: broadcast to all channel members

### USER — Set Username and Real Name

**Syntax:** `USER <username> <mode> <unused> :<realname>`

**Behavior:**
- Required during registration (along with NICK)
- `<username>`: local username (no validation, accept as-is)
- `<mode>`: ignored (RFC requires it but mode bits are not used in MVP)
- `<unused>`: historically hostname, ignored
- `<realname>`: free-form text after the colon, stored as "real name"
- Once both NICK and USER are received, registration is complete

**Responses:**
- Success: Complete registration and send welcome sequence (001-004)
- Failure: ERR_NEEDMOREPARAMS (461) if insufficient parameters
- If already registered: ERR_ALREADYREGISTRED (462)

**Edge Cases:**
- USER before NICK: allowed, registration completes when both received
- Multiple USER commands: only first one is accepted, subsequent ones send ERR_ALREADYREGISTRED

### JOIN — Join a Channel

**Syntax:** `JOIN <channel>`

**Behavior:**
- Channel names must start with `#`
- Maximum channel name length: 50 characters
- If channel doesn't exist: create it automatically
- If user is already in channel: silently ignore
- Add user to channel's member list
- Send JOIN confirmation to the joining user and all channel members
- Send NAMES reply (353/366) to the joining user

**Responses:**
- Success:
  - `:user!username@host JOIN #channel` (to self and all channel members)
  - RPL_NAMREPLY (353): list of users in channel
  - RPL_ENDOFNAMES (366): end of names list
- Failure:
  - ERR_NEEDMOREPARAMS (461): if no channel specified
  - ERR_NOSUCHCHANNEL (403): if channel name is invalid (doesn't start with #)

**Edge Cases:**
- First user to join creates the channel
- Channel is destroyed when last user leaves (PART or QUIT)
- User can be in multiple channels simultaneously

### PART — Leave a Channel

**Syntax:** `PART <channel> [:<reason>]`

**Behavior:**
- Remove user from channel's member list
- Broadcast PART message to all channel members (including the leaving user)
- If channel becomes empty, destroy it
- Reason message is optional

**Responses:**
- Success: `:user!username@host PART #channel :[reason]` (to self and all channel members)
- Failure:
  - ERR_NEEDMOREPARAMS (461): if no channel specified
  - ERR_NOSUCHCHANNEL (403): if channel doesn't exist
  - ERR_NOTONCHANNEL (442): if user is not in the channel

**Edge Cases:**
- PART from non-existent channel: send ERR_NOSUCHCHANNEL
- PART from channel user isn't in: send ERR_NOTONCHANNEL

### PRIVMSG — Send Message

**Syntax:** `PRIVMSG <target> :<message>`

**Behavior:**
- `<target>` can be a channel name (starting with #) or a nickname
- For channel messages: relay to all users in the channel EXCEPT the sender
- For direct messages: relay to the target user only
- No server response on success (silent delivery)

**Responses:**
- Success: No response to sender; relay to recipients as `:sender!username@host PRIVMSG <target> :<message>`
- Failure:
  - ERR_NORECIPIENT (411): if no target specified
  - ERR_NOTEXTTOSEND (412): if no message text specified
  - ERR_NOSUCHNICK (401): if target nickname doesn't exist
  - ERR_NOSUCHCHANNEL (403): if target channel doesn't exist
  - ERR_CANNOTSENDTOCHAN (404): if user is not in the target channel

**Edge Cases:**
- Message to channel the user is not in: send ERR_CANNOTSENDTOCHAN
- Message to non-existent user: send ERR_NOSUCHNICK
- Empty message: send ERR_NOTEXTTOSEND

### QUIT — Disconnect

**Syntax:** `QUIT [:<message>]`

**Behavior:**
- Broadcast QUIT message to all channels the user is in
- Remove user from all channels
- Close the TCP connection
- Message is optional

**Responses:**
- Success:
  - `:user!username@host QUIT :[message]` (to all channel members)
  - `ERROR :Closing Link: <host> (Client Quit)` (to the quitting client)
  - Then close connection
- No failure modes (always succeeds)

**Edge Cases:**
- QUIT while not fully registered: close connection without broadcasts
- QUIT with no message: use default "Client Quit"

### PING — Keepalive Request

**Syntax:** `PING <token>`

**Behavior:**
- Server responds with PONG containing the same token
- Used by clients to verify connection is alive
- Token can be any string

**Responses:**
- Success: `PONG <server-name> :<token>`

**Edge Cases:**
- PING with no token: respond with PONG anyway (empty token)
- Multiple PINGs: each gets a PONG

### PONG — Keepalive Response

**Syntax:** `PONG <token>`

**Behavior:**
- Sent by client in response to server PING (if server initiates keepalive)
- In MVP, server does not initiate PING, so this is a no-op
- Silently accept and ignore

**Responses:**
- None (command is accepted silently)

## Numeric Replies

The server sends these numeric replies to communicate status and responses to clients. Format is always:
```
:<server-name> <numeric> <client-nick> <parameters...>
```

### Welcome/Registration Numerics (001-004)

**001 RPL_WELCOME**
```
:server 001 nick :Welcome to the Internet Relay Network nick!user@host
```
Sent when registration completes (both NICK and USER received).

**002 RPL_YOURHOST**
```
:server 002 nick :Your host is <server-name>, running version <version>
```
Server identification.

**003 RPL_CREATED**
```
:server 003 nick :This server was created <date>
```
Server creation timestamp.

**004 RPL_MYINFO**
```
:server 004 nick <server-name> <version> <user-modes> <channel-modes>
```
Server parameters. For MVP: `<user-modes>` and `<channel-modes>` are empty.

### Names Reply Numerics (353, 366)

**353 RPL_NAMREPLY**
```
:server 353 nick = #channel :nick1 nick2 nick3
```
List of users in a channel. The `=` indicates a public channel. Sent after JOIN.

**366 RPL_ENDOFNAMES**
```
:server 366 nick #channel :End of /NAMES list
```
Marks the end of the NAMES list. Always follows one or more RPL_NAMREPLY messages.

### Error Numerics

**401 ERR_NOSUCHNICK**
```
:server 401 nick target :No such nick/channel
```
Target nickname does not exist (for PRIVMSG).

**403 ERR_NOSUCHCHANNEL**
```
:server 403 nick channel :No such channel
```
Channel does not exist or channel name is invalid.

**404 ERR_CANNOTSENDTOCHAN**
```
:server 404 nick #channel :Cannot send to channel
```
User is not in the channel they're trying to message.

**411 ERR_NORECIPIENT**
```
:server 411 nick :No recipient given (PRIVMSG)
```
PRIVMSG sent without a target.

**412 ERR_NOTEXTTOSEND**
```
:server 412 nick :No text to send
```
PRIVMSG sent without message text.

**431 ERR_NONICKNAMEGIVEN**
```
:server 431 nick :No nickname given
```
NICK command sent with no parameter.

**432 ERR_ERRONEUSNICKNAME**
```
:server 432 nick nickname :Erroneous nickname
```
Nickname contains invalid characters or format.

**433 ERR_NICKNAMEINUSE**
```
:server 433 nick nickname :Nickname is already in use
```
Requested nickname is taken.

**442 ERR_NOTONCHANNEL**
```
:server 442 nick #channel :You're not on that channel
```
User tried to PART a channel they're not in.

**461 ERR_NEEDMOREPARAMS**
```
:server 461 nick command :Not enough parameters
```
Command missing required parameters.

**462 ERR_ALREADYREGISTRED**
```
:server 462 nick :You may not reregister
```
Client tried to send USER after already registered.

## Connection Lifecycle

### 1. TCP Connection Established
- Client connects to server on port 6667
- Server allocates a connection object
- Connection is in "unregistered" state

### 2. Registration Phase
- Client sends NICK and USER commands (order doesn't matter)
- Server validates both commands
- Once both are valid and received, registration completes
- Server sends welcome sequence: RPL_WELCOME (001), RPL_YOURHOST (002), RPL_CREATED (003), RPL_MYINFO (004)
- Connection transitions to "registered" state

### 3. Active Phase
- Client can now send JOIN, PART, PRIVMSG, QUIT
- Client must respond to server PING (if implemented)
- Server routes messages and broadcasts events

### 4. Disconnection
- Normal: Client sends QUIT
  - Server broadcasts QUIT to all channels
  - Server removes user from all channels
  - Server sends ERROR message
  - Server closes TCP socket
- Abnormal: TCP connection drops
  - Server detects broken connection
  - Server broadcasts QUIT with "Connection reset by peer" or similar
  - Server removes user from all channels

### 5. Cleanup
- Remove user from all data structures
- Free memory
- Close socket

## Channel Semantics

### Channel Creation
- Channels are created automatically on first JOIN
- No pre-registration or setup required
- Channel name must start with `#`
- Valid characters: `[a-zA-Z0-9_-]` after the `#`

### Channel Membership
- Users join channels with JOIN command
- Users leave channels with PART or QUIT
- A user can be in multiple channels simultaneously
- Channel member list is maintained per-channel

### Message Routing
- PRIVMSG to a channel is broadcast to all members EXCEPT the sender
- Message format: `:sender!user@host PRIVMSG #channel :message text`
- Recipients see the message as if it came from the sender (relayed, not modified)

### Channel Destruction
- When the last user leaves a channel (via PART or QUIT), the channel is destroyed
- No persistent channels
- Next JOIN to that channel name creates a fresh channel

### No Operators or Modes
- All users in a channel have equal privileges
- No channel operators (no `@` prefix on nicks)
- No channel modes (+n, +t, +m, etc.)
- No user modes (+o, +v, etc.)
- Anyone in the channel can send messages

## Constraints

### Technical Constraints
- **Single-server only**: No server-to-server (S2S) protocol
- **No persistence**: All state is in-memory; restart loses all data
- **No authentication**: Anyone can connect with any nickname (if not taken)
- **No rate limiting**: Clients can send commands as fast as they want (MVP trusts well-behaved clients)
- **No TLS**: Plain TCP connections only
- **TCP only**: No UDP, WebSocket, or other transports

### Odin-Specific Implementation Notes
- Use `core:net` for TCP socket handling
- Use `core:thread` for concurrency (one thread handling all connections or thread-per-connection)
- Use `core:sync` for mutexes if using shared state
- Message parsing: manual string parsing (no regex in Odin core)
- Data structures: dynamic arrays (`[dynamic]`), maps (`map[string]T`), or custom structures

### Scalability Limits (MVP)
- Assume small number of concurrent users (< 100)
- Assume small number of channels (< 50)
- No optimization for high throughput
- Simple linear search for users/channels is acceptable

## Excluded Features

### Network Features
- **Server-to-server linking**: Out of scope. Single-server design means no federation with other IRC servers.
  - *Why*: Significantly increases complexity (S2S protocol, network topology, nick collision handling).

- **TLS/SSL**: No encrypted connections.
  - *Why*: Requires certificate management and TLS library integration. Not essential for MVP functionality testing.

### User Management
- **NickServ/ChanServ**: No authentication or registration services.
  - *Why*: Requires persistent database and password handling. Not needed for basic client testing.

- **User modes**: No invisible mode (+i), wallops (+w), operator (+o), etc.
  - *Why*: Not needed for basic messaging. Adds complexity to mode parsing and state management.

- **WHO/WHOIS**: No user information queries.
  - *Why*: Not essential for sending messages. Clients can see NAMES for channel membership.

### Channel Features
- **Channel modes**: No +n (no external messages), +t (topic protection), +m (moderated), +i (invite-only), +k (key), etc.
  - *Why*: MVP uses default "anyone can join, anyone can talk" policy. Modes add significant parsing and state complexity.

- **Channel operators**: No +o (op), +v (voice), or privilege system.
  - *Why*: No need for moderation in MVP. All users are equal.

- **KICK/BAN**: No channel moderation commands.
  - *Why*: No operator privileges means no enforcement mechanism. Not needed for basic messaging.

- **TOPIC**: No channel topic management (or trivial read-only topic).
  - *Why*: Not essential for message exchange. Can be added easily later if needed.

- **INVITE**: No invite-only channels or INVITE command.
  - *Why*: All channels are open in MVP. Invite logic requires mode support.

### Protocol Extensions
- **DCC (Direct Client-to-Client)**: No file transfers or direct connections.
  - *Why*: DCC is a client-side protocol extension, not server functionality. Out of scope.

- **CTCP (Client-To-Client Protocol)**: No CTCP VERSION, PING, TIME, etc.
  - *Why*: CTCP is embedded in PRIVMSG but requires special parsing. Not needed for MVP validation.

### Server Administration
- **OPER command**: No server operators.
  - *Why*: No administrative functions to perform in MVP. All clients are equal.

- **KILL/GLINE/KLINE**: No remote user disconnection or bans.
  - *Why*: No operator privileges or ban database. Not needed for basic functionality.

- **REHASH/RESTART**: No runtime reconfiguration.
  - *Why*: Simple restart of the process is sufficient for MVP.

### Advanced Features
- **Message history**: No scrollback or logging.
  - *Why*: Clients connecting see only new messages. Persistent logs are out of scope.

- **Services bots**: No built-in bots or automated services.
  - *Why*: Can be implemented as external clients if needed. Not a server requirement.

- **AWAY status**: No away messages.
  - *Why*: Not essential for message delivery. Adds state to track per-user.

- **NICK collision handling**: If a nick is taken, just send ERR_NICKNAMEINUSE. No automatic renaming.
  - *Why*: Client is responsible for choosing a different nick. Simple and sufficient for MVP.

### Rationale Summary
The MVP focuses on the core IRC experience: connect, register, join a channel, send/receive messages, disconnect. Everything else is deferred to keep the implementation simple, testable, and achievable in a reasonable timeframe. The goal is a server that real IRC clients can use for basic chatting, which validates the BDD→TDD pipeline and Odin implementation approach.
