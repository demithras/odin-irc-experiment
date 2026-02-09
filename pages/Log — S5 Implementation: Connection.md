- **Log — S5 Implementation: Connection** #log/detail #stage/5
  type:: log
  status:: complete
  stage:: 5
  feature:: [[Connection]]
  summary-page:: [[Stage 5 — Implementation: Connection]]
  - **Overview**
    - Implementing Odin proc bodies for [[Connection]] feature using strict RED->GREEN->REFACTOR TDD.
    - Working from contract specification in `docs/contract.md`.
  - **Cycle 1: `validate_nickname()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:22:02] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:22:02] The random seed sent to every test is: 2982331072699163. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:22:02] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:22:02] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:22:02] [validation.odin:17:validate_nickname()] panic: TODO: validate_nickname
        Finished 1 test in 10.194ms. The test failed.
        - irc.test_validate_nickname 	panic: TODO: validate_nickname
        ```
    - **GREEN — Test Passes**
    - Implementation:
      - ```
        validate_nickname :: proc(nickname: string) -> bool {
        // Empty check
        if len(nickname) == 0 {
        return false
        }
        // Length check
        if len(nickname) > MAX_NICKNAME_LENGTH {
        return false
        }
        // Cannot start with digit
        if nickname[0] >= '0' && nickname[0] <= '9' {
        return false
        }
        // No spaces check
        if strings.contains(nickname, " ") {
        return false
        }
        return true
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:22:11] Starting test runner with 1 thread. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:22:11] The random seed sent to every test is: 2982340173885267. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:22:11] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:22:11] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 1 test in 59µs. The test was successful.
        ```
    - **REFACTOR**
    - None needed — implementation is clean and minimal.
  - **Cycle 2: `validate_user_params()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:22:22] Starting test runner with 2 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:22:22] The random seed sent to every test is: 2982350536962996. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:22:22] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:22:22] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:22:22] [validation.odin:64:validate_user_params()] panic: TODO: validate_user_params
        Finished 2 tests in 3.206ms. 1 test failed.
        - irc.test_validate_user_params 	panic: TODO: validate_user_params
        ```
    - **GREEN — Test Passes**
    - Implementation:
      - ```
        validate_user_params :: proc(params: []string) -> bool {
        // USER command requires at least 4 parameters
        return len(params) >= 4
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:22:28] Starting test runner with 2 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:22:28] The random seed sent to every test is: 2982357123647708. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:22:28] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:22:28] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 2 tests in 65µs. All tests were successful.
        ```
    - **REFACTOR**
    - None needed — single-line implementation is optimal.
  - **Cycle 3: `message_parse()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:22:46] Starting test runner with 3 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:22:46] The random seed sent to every test is: 2982374613900060. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:22:46] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:22:46] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:22:46] [message.odin:17:message_parse()] panic: TODO: message_parse
        Finished 3 tests in 548µs. 1 test failed.
        - irc.test_message_parse        	panic: TODO: message_parse
        ```
    - **GREEN — Test Passes**
    - Implementation:
      - ```
        message_parse :: proc(raw: string) -> (Message, bool) {
        msg: Message
        msg.params = make([dynamic]string)
        // Strip CRLF
        line := strings.trim_right(raw, "\r\n")
        if len(line) == 0 {
        return msg, false
        }
        rest := line
        // Parse prefix (if starts with :)
        if strings.has_prefix(rest, ":") {
        parts := strings.split_n(rest[1:], " ", 2)
        if len(parts) < 2 {
        return msg, false
        }
        msg.prefix = parts[0]
        rest = parts[1]
        defer delete(parts)
        }
        // Parse trailing parameter (if contains :)
        if idx := strings.index(rest, " :"); idx != -1 {
        msg.trailing = rest[idx+2:]
        rest = rest[:idx]
        }
        // Split remaining into command and params
        tokens := strings.split(rest, " ")
        defer delete(tokens)
        if len(tokens) == 0 {
        return msg, false
        }
        msg.command = tokens[0]
        // Add remaining tokens as params
        for i := 1; i < len(tokens); i += 1 {
        if len(tokens[i]) > 0 {  // Skip empty tokens
        append(&msg.params, tokens[i])
        }
        }
        return msg, true
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:23:06] Starting test runner with 3 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:23:06] The random seed sent to every test is: 2982394894980788. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:23:06] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:23:06] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 3 tests in 279µs. All tests were successful.
        ```
    - **REFACTOR**
    - Fixed Odin syntax error (changed `i++` to `i += 1`).
  - **Cycle 4: `client_is_registered()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:23:19] Starting test runner with 4 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:23:19] The random seed sent to every test is: 2982408060920419. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:23:19] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:23:19] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:23:19] [client.odin:51:client_is_registered()] panic: TODO: client_is_registered
        Finished 4 tests in 8.795ms. 1 test failed.
        - irc.test_client_is_registered 	panic: TODO: client_is_registered
        ```
    - **GREEN — Test Passes**
    - Implementation:
      - ```
        client_is_registered :: proc(client: ^Client) -> bool {
        return client.registration == .Registered
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:23:26] Starting test runner with 4 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:23:26] The random seed sent to every test is: 2982414470828779. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:23:26] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:23:26] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 4 tests in 116µs. All tests were successful.
        ```
    - **REFACTOR**
    - None needed — single-line comparison is optimal.
  - **Cycle 5: `client_set_nickname()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:23:38] Starting test runner with 5 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:23:38] The random seed sent to every test is: 2982426367120739. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:23:38] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:23:38] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:23:38] [client.odin:41:client_set_nickname()] panic: TODO: client_set_nickname
        Finished 5 tests in 2.53ms. 1 test failed.
        - irc.test_client_set_nickname  	panic: TODO: client_set_nickname
        ```
    - **GREEN — Test Passes**
    - Implementation:
      - ```
        client_set_nickname :: proc(client: ^Client, nickname: string) -> bool {
        client.nickname = nickname
        // Update registration state
        switch client.registration {
        case .Unregistered:
        client.registration = .HaveNick
        case .HaveUser:
        client.registration = .Registered
        case .HaveNick, .Registered:
        // Already have nick or fully registered, no state change
        }
        return true
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:23:56] Starting test runner with 5 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:23:56] The random seed sent to every test is: 2982444989882831. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:23:56] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:23:56] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 5 tests in 317µs. All tests were successful.
        ```
    - **REFACTOR**
    - Fixed incomplete switch statement (added cases for HaveNick and Registered).
  - **Cycle 6: `client_set_userinfo()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:24:06] Starting test runner with 6 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:24:06] The random seed sent to every test is: 2982455228661029. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:24:06] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:24:06] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:24:06] [client.odin:77:client_set_userinfo()] panic: TODO: client_set_userinfo
        Finished 6 tests in 2.967ms. 1 test failed.
        - irc.test_client_set_userinfo  	panic: TODO: client_set_userinfo
        ```
    - **GREEN — Test Passes**
    - Implementation:
      - ```
        client_set_userinfo :: proc(client: ^Client, username: string, realname: string) {
        client.username = username
        client.realname = realname
        // Update registration state
        switch client.registration {
        case .Unregistered:
        client.registration = .HaveUser
        case .HaveNick:
        client.registration = .Registered
        case .HaveUser, .Registered:
        // Already have user or fully registered, no state change
        }
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:24:14] Starting test runner with 6 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:24:14] The random seed sent to every test is: 2982462574313969. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:24:14] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:24:14] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 6 tests in 157µs. All tests were successful.
        ```
    - **REFACTOR**
    - None needed — mirrors client_set_nickname structure.
  - **Cycle 7: `format_reply()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:24:39] Starting test runner with 7 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:24:39] The random seed sent to every test is: 2982487722292164. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:24:39] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:24:39] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:24:39] [replies.odin:72:format_reply()] panic: TODO: format_reply
        Finished 7 tests in 10.195ms. 1 test failed.
        - irc.test_format_reply         	panic: TODO: format_reply
        ```
    - **GREEN — Test Passes (with memory leaks)**
    - Initial implementation using `fmt.aprintf` caused memory leaks.
    - Test output showing leaks:
      - ```
        [INFO ] --- [2026-02-05 21:24:47] Starting test runner with 7 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:24:47] The random seed sent to every test is: 2982496269873235. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:24:47] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:24:47] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [WARN ] --- [2026-02-05 21:24:47] <      206B/      310B> <      206B> (    7/   11) :: irc.test_format_reply
        +++ leak        65B @ 0x63C000078 [builder.odin:171:_builder_stream_proc()]
        +++ leak        59B @ 0x63C0000E3 [builder.odin:171:_builder_stream_proc()]
        +++ leak        26B @ 0x63C0000C1 [builder.odin:171:_builder_stream_proc()]
        +++ leak        56B @ 0x63C000038 [builder.odin:171:_builder_stream_proc()]
        Finished 7 tests in 320µs. All tests were successful.
        ```
    - **REFACTOR — Fixed Memory Leaks**
    - Refactored to use strings.builder with proper cleanup:
      - ```
        format_reply :: proc(server: ^Server, client: ^Client, code: int, params: []string, trailing: string) -> string {
        // Determine target (nickname or *)
        target := client.nickname if len(client.nickname) > 0 else "*"
        // Build reply using string builder
        builder := strings.builder_make()
        defer strings.builder_destroy(&builder)
        strings.write_string(&builder, ":server ")
        fmt.sbprintf(&builder, "%03d ", code)
        strings.write_string(&builder, target)
        // Add extra params if any
        for param in params {
        strings.write_string(&builder, " ")
        strings.write_string(&builder, param)
        }
        strings.write_string(&builder, " :")
        strings.write_string(&builder, trailing)
        strings.write_string(&builder, "\r\n")
        return strings.clone(strings.to_string(builder))
        }
        ```
    - Also added `defer delete()` calls in test for returned strings.
    - Test output after refactor (no leaks):
      - ```
        [INFO ] --- [2026-02-05 21:25:06] Starting test runner with 7 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:25:06] The random seed sent to every test is: 2982514384459681. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:25:06] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:25:06] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 7 tests in 10.132ms. All tests were successful.
        ```
  - **Cycle 8: `client_send()`** #tdd/cycle
    - **Implementation**
    - Simple wrapper around `net.send_tcp()`:
      - ```
        client_send :: proc(client: ^Client, message: string) {
        // Send message bytes to client socket
        bytes := transmute([]byte)message
        net.send_tcp(client.socket, bytes)
        }
        ```
    - No RED/GREEN cycle for this proc — testing requires actual socket I/O which is covered by BDD integration tests.
  - **Cycle 9: Reply Send Functions** #tdd/cycle
    - **Implementation**
    - All reply send functions follow same pattern: format + send.
    - Examples:
      - ```
        send_welcome :: proc(server: ^Server, client: ^Client) {
        send_rpl_welcome(server, client)
        send_rpl_yourhost(server, client)
        send_rpl_created(server, client)
        send_rpl_myinfo(server, client)
        }
        send_rpl_welcome :: proc(server: ^Server, client: ^Client) {
        reply := format_reply(server, client, RPL_WELCOME, []string{}, "Welcome")
        defer delete(reply)
        client_send(client, reply)
        }
        send_err_erroneusnickname :: proc(server: ^Server, client: ^Client, nickname: string) {
        reply := format_reply(server, client, ERR_ERRONEUSNICKNAME, []string{nickname}, "Erroneous nickname")
        defer delete(reply)
        client_send(client, reply)
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:25:57] Starting test runner with 9 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:25:57] The random seed sent to every test is: 2982565569890337. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:25:57] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:25:57] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 9 tests in 212µs. All tests were successful.
        ```
  - **Cycle 10: `server_register_nickname()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:26:14] Starting test runner with 10 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:26:14] The random seed sent to every test is: 2982582594804514. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:26:14] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:26:14] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:26:14] [server.odin:48:server_register_nickname()] panic: TODO: server_register_nickname
        Finished 10 tests in 10.395ms. 1 test failed.
        - irc.test_server_register_nickname 	panic: TODO: server_register_nickname
        ```
    - **GREEN — Test Passes**
    - Implementation:
      - ```
        server_register_nickname :: proc(server: ^Server, client: ^Client, nickname: string) -> bool {
        sync.mutex_lock(&server.clients_mutex)
        defer sync.mutex_unlock(&server.clients_mutex)
        // Check if nickname already exists
        if nickname in server.nicknames {
        return false
        }
        // Register the nickname
        server.nicknames[nickname] = client
        return true
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:26:23] Starting test runner with 10 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:26:23] The random seed sent to every test is: 2982591320704169. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:26:23] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:26:23] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 10 tests in 238µs. All tests were successful.
        ```
    - **REFACTOR**
    - None needed — mutex-protected map access is idiomatic.
  - **Cycle 11: `handle_nick()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:26:39] Starting test runner with 11 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:26:39] The random seed sent to every test is: 2982607494000996. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:26:39] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:26:39] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:26:39] [handlers.odin:8:handle_nick()] panic: TODO: handle_nick
        [WARN ] --- [2026-02-05 21:26:39] <      128B/      160B> <      160B> (    1/    2) :: irc.test_handle_nick
        +++ leak       128B @ 0x671000060 [message.odin:58:message_parse()]
        Finished 11 tests in 11.581ms. 1 test failed.
        - irc.test_handle_nick              	panic: TODO: handle_nick
        ```
    - **GREEN — Test Passes**
    - Implementation:
      - ```
        handle_nick :: proc(server: ^Server, client: ^Client, message: ^Message) {
        // Check if nickname provided
        if len(message.params) == 0 || len(message.params[0]) == 0 {
        send_err_nonicknamegiven(server, client)
        return
        }
        nickname := message.params[0]
        // Validate nickname format
        if !validate_nickname(nickname) {
        send_err_erroneusnickname(server, client, nickname)
        return
        }
        // Check if nickname already in use
        if !server_register_nickname(server, client, nickname) {
        send_err_nicknameinuse(server, client, nickname)
        return
        }
        // Set nickname on client (updates registration state)
        client_set_nickname(client, nickname)
        // If registration complete, send welcome
        if client_is_registered(client) {
        send_welcome(server, client)
        }
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:26:49] Starting test runner with 11 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:26:49] The random seed sent to every test is: 2982617839474646. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:26:49] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:26:49] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 11 tests in 381µs. All tests were successful.
        ```
    - **REFACTOR**
    - None needed — implementation follows contract specification exactly.
  - **Cycle 12: `handle_user()`** #tdd/cycle
    - **RED — Test Fails**
      - ```
        [INFO ] --- [2026-02-05 21:26:59] Starting test runner with 12 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:26:59] The random seed sent to every test is: 2982628144011975. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:26:59] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:26:59] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        [FATAL] --- [2026-02-05 21:26:59] [handlers.odin:65:handle_user()] panic: TODO: handle_user
        [WARN ] --- [2026-02-05 21:26:59] <      128B/      192B> <      192B> (    1/    2) :: irc.test_handle_user
        +++ leak       128B @ 0xAEF800080 [message.odin:58:message_parse()]
        Finished 12 tests in 561µs. 1 test failed.
        - irc.test_handle_user              	panic: TODO: handle_user
        ```
    - **GREEN — Test Passes**
    - Implementation:
      - ```
        handle_user :: proc(server: ^Server, client: ^Client, message: ^Message) {
        // Check if already registered
        if client_is_registered(client) {
        send_err_alreadyregistred(server, client)
        return
        }
        // Combine params and trailing into full param list
        // USER command format: USER <username> <mode> <unused> :<realname>
        // We need at least 3 params + trailing (or 4+ params total)
        param_count := len(message.params)
        has_trailing := len(message.trailing) > 0
        // Need at least 4 parameters total (including trailing)
        if param_count < 3 || !has_trailing {
        send_err_needmoreparams(server, client, "USER")
        return
        }
        username := message.params[0]
        realname := message.trailing
        // Set user info (updates registration state)
        client_set_userinfo(client, username, realname)
        // If registration complete, send welcome
        if client_is_registered(client) {
        send_welcome(server, client)
        }
        }
        ```
    - Test output:
      - ```
        [INFO ] --- [2026-02-05 21:27:11] Starting test runner with 12 threads. Set with -define:ODIN_TEST_THREADS=n.
        [INFO ] --- [2026-02-05 21:27:11] The random seed sent to every test is: 2982639800779899. Set with -define:ODIN_TEST_RANDOM_SEED=n.
        [INFO ] --- [2026-02-05 21:27:11] Memory tracking is enabled. Tests will log their memory usage if there's an issue.
        [INFO ] --- [2026-02-05 21:27:11] < Final Mem/ Total Mem> <  Peak Mem> (#Free/Alloc) :: [package.test_name]
        Finished 12 tests in 501µs. All tests were successful.
        ```
    - **REFACTOR**
    - None needed — follows contract specification for parameter validation.
  - **Summary**
    - **Total TDD Cycles**: 12
    - **All Tests Passing**: ✅
    - **Memory Leaks**: None (after Cycle 7 refactor)
    - ### Procs Implemented (12 total)
      - 1. `validate_nickname()` — nickname validation rules
      - 2. `validate_user_params()` — USER parameter count check
      - 3. `message_parse()` — IRC protocol message parser
      - 4. `client_is_registered()` — registration state check
      - 5. `client_set_nickname()` — set nickname with state transition
      - 6. `client_set_userinfo()` — set username/realname with state transition
      - 7. `format_reply()` — format numeric replies
      - 8. `client_send()` — send bytes to socket
      - 9. Reply send functions (9 procs) — send specific IRC replies
      - 10. `server_register_nickname()` — register nickname in server map
      - 11. `handle_nick()` — NICK command handler
      - 12. `handle_user()` — USER command handler
    - ### Next Steps
    - Remaining infrastructure procs to implement (not part of core TDD but needed for server to run):
      - `server_create()`, `server_destroy()`, `server_run()`
      - `server_accept_connections()`, `server_handle_client()`
      - `client_create()`, `client_destroy()`
      - `message_destroy()`, `message_format()`
      - `dispatch_command()`
    - These will be implemented to enable the server binary to build and run BDD tests.
