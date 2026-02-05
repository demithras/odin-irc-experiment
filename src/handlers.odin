package irc

import "core:testing"

// handle_nick processes the NICK command
// Validates nickname format and uniqueness, updates client state
handle_nick :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Check if nickname provided
	if len(message.params) == 0 || len(message.params[0]) == 0 {
		send_err_nonicknamegiven(server, client)
		return
	}

	// NICK must have exactly 1 parameter (no spaces allowed)
	if len(message.params) > 1 {
		// Spaces in nickname - treat as erroneous
		// Reconstruct the full attempted nickname for error message
		send_err_erroneusnickname(server, client, message.params[0])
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

@(test)
test_handle_nick :: proc(t: ^testing.T) {
	server: Server
	server.nicknames = make(map[string]^Client)
	defer delete(server.nicknames)

	client: Client
	client.registration = .Unregistered

	// Test valid NICK
	msg, _ := message_parse("NICK alice\r\n")
	defer delete(msg.params)
	handle_nick(&server, &client, &msg)
	testing.expect(t, client.nickname == "alice", "Nickname should be set")
	testing.expect(t, client.registration == .HaveNick, "Should transition to HaveNick")

	// Test completing registration (USER already sent)
	client2: Client
	client2.registration = .HaveUser
	msg2, _ := message_parse("NICK bob\r\n")
	defer delete(msg2.params)
	handle_nick(&server, &client2, &msg2)
	testing.expect(t, client2.registration == .Registered, "Should complete registration")

	// Test NICK with spaces (multi-param) - should be treated as erroneous
	client3: Client
	client3.registration = .Unregistered
	msg3, _ := message_parse("NICK nick with spaces\r\n")
	defer delete(msg3.params)
	handle_nick(&server, &client3, &msg3)
	testing.expect(t, client3.nickname == "", "Nickname should not be set for multi-param NICK")
	testing.expect(t, client3.registration == .Unregistered, "Should remain Unregistered for erroneous nickname")
}

// handle_user processes the USER command
// Sets client username and realname, completes registration if NICK already set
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

@(test)
test_handle_user :: proc(t: ^testing.T) {
	server: Server
	client: Client
	client.registration = .Unregistered

	// Test valid USER
	msg, _ := message_parse("USER alice 0 * :Alice Smith\r\n")
	defer delete(msg.params)
	handle_user(&server, &client, &msg)
	testing.expect(t, client.username == "alice", "Username should be set")
	testing.expect(t, client.realname == "Alice Smith", "Realname should be set")
	testing.expect(t, client.registration == .HaveUser, "Should transition to HaveUser")

	// Test completing registration (NICK already sent)
	client2: Client
	client2.registration = .HaveNick
	msg2, _ := message_parse("USER bob 0 * :Bob Jones\r\n")
	defer delete(msg2.params)
	handle_user(&server, &client2, &msg2)
	testing.expect(t, client2.registration == .Registered, "Should complete registration")
}

// handle_ping processes the PING command
handle_ping :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Stub - not part of Connection feature
}

// handle_privmsg processes the PRIVMSG command
handle_privmsg :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Stub - not part of Connection feature
}

// handle_join processes the JOIN command
handle_join :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Stub - not part of Connection feature
}

// handle_part processes the PART command
handle_part :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Stub - not part of Connection feature
}

// handle_quit processes the QUIT command
handle_quit :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Stub - not part of Connection feature
}

// dispatch_command routes an IRC message to the appropriate handler
dispatch_command :: proc(server: ^Server, client: ^Client, message: ^Message) {
	switch message.command {
	case "NICK":
		handle_nick(server, client, message)
	case "USER":
		handle_user(server, client, message)
	case "PING":
		handle_ping(server, client, message)
	case "PRIVMSG":
		handle_privmsg(server, client, message)
	case "JOIN":
		handle_join(server, client, message)
	case "PART":
		handle_part(server, client, message)
	case "QUIT":
		handle_quit(server, client, message)
	case:
		// Unknown command - ignore for now
	}
}
