# Stage 3 Architecture Log — Connection Feature

## Decision 1: Server-Client Architecture #arch/decision

- **Context**: Need to handle multiple simultaneous client connections with TCP sockets
- **Options considered**:
  1. Single-threaded with select/poll
  2. Thread-per-client model
  3. Thread pool with worker queue
- **Chosen**: Thread-per-client model (option 2)
  - Simpler to implement for initial version
  - Odin's `core:thread` provides lightweight threading
  - Each client gets isolated state and blocking I/O
  - Can optimize later if needed
- **Odin reference**: `src/server.odin::Server`, `src/server.odin::server_handle_client`
- **Test reference**: `features/connection.feature` requires concurrent client handling (multiple clients in scenarios)

## Decision 2: Registration State Machine #arch/decision

- **Context**: IRC registration requires both NICK and USER commands in any order
- **Options considered**:
  1. Boolean flags for nick_received and user_received
  2. Enum-based state machine with explicit states
  3. Single "registered" boolean checked via nickname/username presence
- **Chosen**: Enum-based state machine (option 2)
  - Explicit states: Unregistered, HaveNick, HaveUser, Registered
  - Self-documenting code
  - Easier to extend for additional states (e.g., password authentication)
  - Clear state transitions in handlers
- **Odin reference**: `src/client.odin::RegistrationState`, `src/client.odin::Client.registration`
- **Test reference**:
  - `features/connection.feature:9-16` (NICK then USER)
  - `features/connection.feature:18-25` (USER then NICK)

## Decision 3: Message Parsing Structure #arch/decision

- **Context**: IRC messages follow format: `[":prefix "] command [params] [":" trailing]`
- **Options considered**:
  1. Parse on-demand in each handler
  2. Centralized parser returning structured Message type
  3. String slices with manual parsing
- **Chosen**: Centralized parser with Message struct (option 2)
  - Single source of truth for parsing logic
  - Testable in isolation
  - Handles edge cases consistently (spaces, colons, CRLF)
  - Dynamic array for params handles variable-length parameter lists
- **Odin reference**: `src/message.odin::Message`, `src/message.odin::message_parse`
- **Test reference**: `tests/irc_client.py:33-52` shows expected message formats

## Decision 4: Nickname Registry with Map #arch/decision

- **Context**: Need to prevent duplicate nicknames and look up clients by nickname
- **Options considered**:
  1. Linear search through clients list
  2. Map[string]^Client for O(1) lookup
  3. Separate nickname validation service
- **Chosen**: Map[string]^Client in Server (option 2)
  - Fast lookup for nickname collision detection
  - Simple to maintain (add on registration, remove on disconnect)
  - Thread-safe with Server.clients_mutex
- **Odin reference**: `src/server.odin::Server.nicknames`, `src/server.odin::server_register_nickname`
- **Test reference**: `features/connection.feature:27-31` (ERR_NICKNAMEINUSE scenario)

## Decision 5: Validation Module Separation #arch/decision

- **Context**: Nickname and command parameter validation needed in multiple places
- **Options considered**:
  1. Inline validation in handlers
  2. Separate validation module with pure functions
  3. Methods on Client struct
- **Chosen**: Separate validation module (option 2)
  - Pure functions easy to test
  - Reusable across handlers
  - Constants (MAX_NICKNAME_LENGTH) in one place
  - No client state coupling
- **Odin reference**: `src/validation.odin::validate_nickname`, `src/validation.odin::validate_user_params`
- **Test reference**:
  - `features/connection.feature:33-40` (nickname validation rules)
  - `features/connection.feature:52-56` (USER parameter validation)

## Decision 6: Reply Code Constants and Formatters #arch/decision

- **Context**: IRC numeric replies (001-004, 431-433, 461-462) used in multiple handlers
- **Options considered**:
  1. Magic numbers in handlers
  2. Constants with manual string formatting
  3. Constants with dedicated formatter functions per reply
- **Chosen**: Constants + dedicated formatters (option 3)
  - Type-safe constants (int, not string)
  - Each reply has specific format requirements
  - Easy to verify against RFC 1459
  - Reduces duplication in handlers
- **Odin reference**: `src/replies.odin::RPL_WELCOME`, `src/replies.odin::send_welcome`, etc.
- **Test reference**: `tests/steps/connection_steps.py:11-19` defines expected reply codes

## Decision 7: Command Dispatch Pattern #arch/decision

- **Context**: Route parsed messages to appropriate handler functions
- **Options considered**:
  1. Giant if/else chain in main loop
  2. Map[string]HandlerProc for command dispatch
  3. Centralized dispatch_command function with switch
- **Chosen**: Centralized dispatch function (option 3)
  - Clear single entry point for all commands
  - Easy to add logging/metrics at dispatch level
  - Type-safe (no function pointers needed for now)
  - Can optimize to map-based dispatch later if needed
- **Odin reference**: `src/handlers.odin::dispatch_command`
- **Test reference**: All scenarios send commands that need routing (NICK, USER, etc.)

## Decision 8: Client Send Abstraction #arch/decision

- **Context**: Need to send both raw messages and formatted numeric replies to clients
- **Options considered**:
  1. Single client_send(raw_string) function
  2. Separate client_send_raw and client_send_reply functions
  3. Message builder pattern
- **Chosen**: Separate functions (option 2)
  - client_send() for raw strings (simple messages, PING/PONG)
  - client_send_reply() for numeric replies with parameters
  - Type-safe reply formatting
  - Clear intent at call site
- **Odin reference**: `src/client.odin::client_send`, `src/client.odin::client_send_reply`
- **Test reference**: `tests/irc_client.py:54-64` shows how clients receive formatted messages

## Decision 9: Server Created Time #arch/decision

- **Context**: RPL_CREATED (003) reply needs server creation timestamp
- **Options considered**:
  1. Generate timestamp on each RPL_CREATED send
  2. Store server creation time at startup
  3. Hardcoded string
- **Chosen**: Store creation time (option 2)
  - Accurate representation of server uptime
  - Single source of truth
  - Can be used for other server info queries
- **Odin reference**: `src/server.odin::Server.created_time`
- **Test reference**: `features/connection.feature:15` (RPL_CREATED in welcome sequence)

## Decision 10: Mutex Granularity #arch/decision

- **Context**: Thread-safe access to shared state (clients map, nicknames map)
- **Options considered**:
  1. Single global mutex for all server state
  2. Separate mutexes for clients and nicknames
  3. Per-client mutexes plus server-level mutex
- **Chosen**: Single server mutex + per-client mutex (option 3)
  - Server.clients_mutex protects clients map and nicknames map
  - Client.mutex protects individual client fields (nickname, channels, etc.)
  - Coarse enough to avoid deadlocks
  - Fine enough to allow concurrent client operations
- **Odin reference**: `src/server.odin::Server.clients_mutex`, `src/client.odin::Client.mutex`
- **Test reference**: Implicit in concurrent scenarios where multiple clients operate simultaneously
