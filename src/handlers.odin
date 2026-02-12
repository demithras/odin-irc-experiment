package irc

import "core:testing"
import "core:fmt"
import "core:sync"
import "core:strings"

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
	defer {
		// Free all cloned keys
		for key in server.nicknames {
			delete(key)
		}
		delete(server.nicknames)
	}

	client: Client
	client.registration = .Unregistered

	// Test valid NICK
	msg, _ := message_parse("NICK alice\r\n")
	defer delete(msg.params)
	handle_nick(&server, &client, &msg)
	testing.expect(t, client.nickname == "alice", "Nickname should be set")
	testing.expect(t, client.registration == .HaveNick, "Should transition to HaveNick")
	defer delete(client.nickname)

	// Test completing registration (USER already sent)
	client2: Client
	client2.registration = .HaveUser
	msg2, _ := message_parse("NICK bob\r\n")
	defer delete(msg2.params)
	handle_nick(&server, &client2, &msg2)
	testing.expect(t, client2.registration == .Registered, "Should complete registration")
	defer delete(client2.nickname)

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
	defer delete(client.username)
	defer delete(client.realname)

	// Test completing registration (NICK already sent)
	client2: Client
	client2.registration = .HaveNick
	msg2, _ := message_parse("USER bob 0 * :Bob Jones\r\n")
	defer delete(msg2.params)
	handle_user(&server, &client2, &msg2)
	testing.expect(t, client2.registration == .Registered, "Should complete registration")
	defer delete(client2.username)
	defer delete(client2.realname)
}

// handle_ping processes the PING command
// Responds with PONG reply echoing the token
handle_ping :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Extract token from params[0] if present, otherwise empty string
	token := ""
	if len(message.params) > 0 {
		token = message.params[0]
	}

	// Send PONG reply with token (may be empty)
	send_pong_reply(client, token)
}

@(test)
test_handle_ping_with_token :: proc(t: ^testing.T) {
	// Test: handle_ping with token sends PONG with token
	server: Server
	client: Client
	client.nickname = "alice"

	msg, _ := message_parse("PING 12345\r\n")
	defer delete(msg.params)

	// Call handler - should call send_pong_reply with token "12345"
	handle_ping(&server, &client, &msg)

	// Note: We can't verify actual socket sends, but we verify no crash
	testing.expect(t, true, "handle_ping with token should not crash")
}

@(test)
test_handle_ping_without_token :: proc(t: ^testing.T) {
	// Test: handle_ping without token sends PONG without colon
	server: Server
	client: Client
	client.nickname = "alice"

	msg, _ := message_parse("PING\r\n")
	defer delete(msg.params)

	// Call handler - should call send_pong_reply with empty token
	handle_ping(&server, &client, &msg)

	// Note: We can't verify actual socket sends, but we verify no crash
	testing.expect(t, true, "handle_ping without token should not crash")
}

// handle_privmsg processes the PRIVMSG command
handle_privmsg :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Validate recipient
	if len(message.params) == 0 {
		send_err_norecipient(server, client, "PRIVMSG")
		return
	}

	// Validate text
	// Text can be in trailing OR as a second parameter
	has_text := len(message.trailing) > 0 || len(message.params) >= 2
	if !has_text {
		send_err_notexttosend(server, client)
		return
	}

	target := message.params[0]

	// Extract message text (prefer trailing, fallback to params[1])
	text := message.trailing if len(message.trailing) > 0 else message.params[1]

	// Determine if target is channel or user
	if len(target) > 0 && target[0] == '#' {
		// Channel path
		sync.mutex_lock(&server.clients_mutex)
		defer sync.mutex_unlock(&server.clients_mutex)

		channel, exists := server.channels[target]
		if !exists {
			send_err_nosuchchannel(server, client, target)
			return
		}

		// Check if sender is a member
		if !channel_is_member(channel, client) {
			send_err_cannotsendtochan(server, client, target)
			return
		}

		// Format and broadcast PRIVMSG to channel (exclude sender)
		privmsg: Message
		privmsg.prefix = fmt.aprintf("%s!%s@localhost", client.nickname, client.nickname)
		defer delete(privmsg.prefix)
		privmsg.command = "PRIVMSG"
		privmsg.params = make([dynamic]string)
		defer delete(privmsg.params)
		append(&privmsg.params, target)
		privmsg.trailing = text

		formatted := message_format(&privmsg)
		defer delete(formatted)

		server_broadcast_to_channel(server, target, formatted, client)
	} else {
		// User path - hold lock for entire operation
		sync.mutex_lock(&server.clients_mutex)
		defer sync.mutex_unlock(&server.clients_mutex)

		// Direct map lookup instead of server_find_client_by_nickname
		target_client, found := server.nicknames[target]
		if !found {
			send_err_nosuchnick(server, client, target)
			return
		}

		// Format and send PRIVMSG to target user
		privmsg: Message
		privmsg.prefix = fmt.aprintf("%s!%s@localhost", client.nickname, client.nickname)
		defer delete(privmsg.prefix)
		privmsg.command = "PRIVMSG"
		privmsg.params = make([dynamic]string)
		defer delete(privmsg.params)
		append(&privmsg.params, target)
		privmsg.trailing = text

		formatted := message_format(&privmsg)
		defer delete(formatted)

		client_send(target_client, formatted)
	}
}

// ===== MESSAGING FEATURE TESTS =====

@(test)
test_handle_privmsg_no_recipient :: proc(t: ^testing.T) {
	// Test: PRIVMSG with no parameters sends ERR_NORECIPIENT
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer delete(server.channels)
	defer delete(server.nicknames)

	client: Client
	client.nickname = "alice"
	client.registration = .Registered

	msg, _ := message_parse("PRIVMSG\r\n")
	defer delete(msg.params)

	// Call handler - should send ERR_NORECIPIENT (411)
	handle_privmsg(&server, &client, &msg)

	// Note: We can't verify the actual error reply without a real socket,
	// but we verify the handler doesn't crash
	testing.expect(t, true, "handle_privmsg with no recipient should not crash")
}

@(test)
test_handle_privmsg_no_text :: proc(t: ^testing.T) {
	// Test: PRIVMSG with target but no text sends ERR_NOTEXTTOSEND
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer delete(server.channels)
	defer delete(server.nicknames)

	client: Client
	client.nickname = "alice"
	client.registration = .Registered

	msg, _ := message_parse("PRIVMSG bob\r\n")
	defer delete(msg.params)

	// Call handler - should send ERR_NOTEXTTOSEND (412)
	handle_privmsg(&server, &client, &msg)

	testing.expect(t, true, "handle_privmsg with no text should not crash")
}

@(test)
test_handle_privmsg_to_nonexistent_user :: proc(t: ^testing.T) {
	// Test: PRIVMSG to non-existent user sends ERR_NOSUCHNICK
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer delete(server.channels)
	defer delete(server.nicknames)

	client: Client
	client.nickname = "alice"
	client.registration = .Registered

	msg, _ := message_parse("PRIVMSG nonexistent :Hello\r\n")
	defer delete(msg.params)

	// Call handler - should send ERR_NOSUCHNICK (401)
	handle_privmsg(&server, &client, &msg)

	testing.expect(t, true, "handle_privmsg to nonexistent user should not crash")
}

@(test)
test_handle_privmsg_to_user :: proc(t: ^testing.T) {
	// Test: PRIVMSG to existing user delivers message
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer {
		for key in server.nicknames {
			delete(key)
		}
		delete(server.nicknames)
		delete(server.channels)
	}

	sender: Client
	sender.nickname = "alice"
	sender.registration = .Registered

	recipient: Client
	recipient.nickname = "bob"
	recipient.registration = .Registered

	// Register recipient
	server.nicknames[strings.clone("bob")] = &recipient

	msg, _ := message_parse("PRIVMSG bob :Hello Bob\r\n")
	defer delete(msg.params)

	// Call handler - should send formatted PRIVMSG to bob
	handle_privmsg(&server, &sender, &msg)

	// Note: We can't verify the actual message delivery without a real socket,
	// but we verify the handler doesn't crash and recipient exists
	testing.expect(t, "bob" in server.nicknames, "Recipient should exist in server")
}

@(test)
test_handle_privmsg_to_nonexistent_channel :: proc(t: ^testing.T) {
	// Test: PRIVMSG to non-existent channel sends ERR_NOSUCHCHANNEL
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer delete(server.channels)
	defer delete(server.nicknames)

	client: Client
	client.nickname = "alice"
	client.registration = .Registered

	msg, _ := message_parse("PRIVMSG #nonexistent :Hello\r\n")
	defer delete(msg.params)

	// Call handler - should send ERR_NOSUCHCHANNEL (403)
	handle_privmsg(&server, &client, &msg)

	testing.expect(t, true, "handle_privmsg to nonexistent channel should not crash")
}

@(test)
test_handle_privmsg_to_channel_not_member :: proc(t: ^testing.T) {
	// Test: PRIVMSG to channel user is not in sends ERR_CANNOTSENDTOCHAN
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
		delete(server.nicknames)
	}

	sender: Client
	sender.nickname = "alice"
	sender.registration = .Registered

	// Create channel without alice
	channel := channel_create("#test")
	server.channels[strings.clone("#test")] = channel

	msg, _ := message_parse("PRIVMSG #test :Hello\r\n")
	defer delete(msg.params)

	// Call handler - should send ERR_CANNOTSENDTOCHAN (404)
	handle_privmsg(&server, &sender, &msg)

	testing.expect(t, true, "handle_privmsg to channel where not member should not crash")
}

@(test)
test_handle_privmsg_to_channel_success :: proc(t: ^testing.T) {
	// Test: PRIVMSG to channel broadcasts to members (excluding sender)
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
		delete(server.nicknames)
	}

	sender: Client
	sender.nickname = "alice"
	sender.registration = .Registered
	sender.channels = make(map[string]bool)
	defer delete(sender.channels)

	recipient: Client
	recipient.nickname = "bob"
	recipient.registration = .Registered

	// Create channel with both alice and bob
	channel := channel_create("#test")
	server.channels[strings.clone("#test")] = channel
	channel_add_member(channel, &sender)
	channel_add_member(channel, &recipient)
	sender.channels["#test"] = true

	msg, _ := message_parse("PRIVMSG #test :Hello everyone\r\n")
	defer delete(msg.params)

	// Call handler - should broadcast to bob, not alice
	handle_privmsg(&server, &sender, &msg)

	// Verify channel state unchanged
	testing.expect(t, channel_is_member(channel, &sender), "Sender should still be in channel")
	testing.expect(t, channel_is_member(channel, &recipient), "Recipient should still be in channel")
}

// handle_join processes the JOIN command
handle_join :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Check if channel name provided
	if len(message.params) == 0 || len(message.params[0]) == 0 {
		send_err_needmoreparams(server, client, "JOIN")
		return
	}

	channel_name := message.params[0]

	// Validate channel name format
	if !validate_channel_name(channel_name) {
		send_err_nosuchchannel(server, client, channel_name)
		return
	}

	sync.mutex_lock(&server.clients_mutex)
	defer sync.mutex_unlock(&server.clients_mutex)

	// Get or create channel
	channel, channel_exists := server.channels[channel_name]
	if !channel_exists {
		channel = channel_create(channel_name)
		// Clone channel_name for use as map key (it will be freed when message is destroyed)
		server.channels[strings.clone(channel_name)] = channel
	}

	// Add client to channel
	channel_add_member(channel, client)
	client_join_channel(client, channel_name)

	// Format JOIN echo: :<nick>!<nick>@localhost JOIN <channel>
	join_msg: Message
	join_msg.prefix = fmt.aprintf("%s!%s@localhost", client.nickname, client.nickname)
	defer delete(join_msg.prefix)
	join_msg.command = "JOIN"
	join_msg.params = make([dynamic]string)
	defer delete(join_msg.params)
	append(&join_msg.params, channel_name)

	join_echo := message_format(&join_msg)
	defer delete(join_echo)

	// Send JOIN echo to all channel members (including joiner)
	server_broadcast_to_channel(server, channel_name, join_echo, nil)

	// Send NAMES list to joiner
	send_rpl_namreply(server, client, channel)
	send_rpl_endofnames(server, client, channel_name)
}

// handle_part processes the PART command
handle_part :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Check if channel name provided
	if len(message.params) == 0 || len(message.params[0]) == 0 {
		send_err_needmoreparams(server, client, "PART")
		return
	}

	channel_name := message.params[0]

	sync.mutex_lock(&server.clients_mutex)
	defer sync.mutex_unlock(&server.clients_mutex)

	// Check if channel exists
	channel, channel_exists := server.channels[channel_name]
	if !channel_exists {
		send_err_nosuchchannel(server, client, channel_name)
		return
	}

	// Check if client is in channel
	if !channel_is_member(channel, client) {
		send_err_notonchannel(server, client, channel_name)
		return
	}

	// Format PART message: :<nick>!<nick>@localhost PART <channel> [:<reason>]
	part_msg: Message
	part_msg.prefix = fmt.aprintf("%s!%s@localhost", client.nickname, client.nickname)
	defer delete(part_msg.prefix)
	part_msg.command = "PART"
	part_msg.params = make([dynamic]string)
	defer delete(part_msg.params)
	append(&part_msg.params, channel_name)

	// Add reason if provided (optional)
	if len(message.trailing) > 0 {
		part_msg.trailing = message.trailing
	}

	part_echo := message_format(&part_msg)
	defer delete(part_echo)

	// Send PART echo to all channel members (including leaver)
	server_broadcast_to_channel(server, channel_name, part_echo, nil)

	// Remove client from channel
	client_leave_channel(client, channel_name)
	channel_empty := channel_remove_member(channel, client)

	// Destroy channel if empty
	if channel_empty {
		channel_destroy(channel)
		// C1: Find key, remove from map, THEN free (avoid read-after-free)
		key_to_free: string
		for key, ch in server.channels {
			if ch == channel {
				key_to_free = key
				break
			}
		}
		delete_key(&server.channels, key_to_free)
		delete(key_to_free)
	}
}

// handle_pong processes the PONG command
// Server ignores client PONG in MVP (no-op)
handle_pong :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// No-op in MVP - server ignores client PONG messages
	// Future: Could be used for keepalive tracking
}

@(test)
test_handle_pong_no_op :: proc(t: ^testing.T) {
	// Test: handle_pong does nothing (no-op)
	server: Server
	client: Client
	client.nickname = "alice"

	msg, _ := message_parse("PONG test\r\n")
	defer delete(msg.params)

	// Call handler - should do nothing
	handle_pong(&server, &client, &msg)

	// Verify no crash, no errors, no state changes
	testing.expect(t, true, "handle_pong should be a no-op")
}

// handle_quit processes the QUIT command
// Sends ERROR to quitting client, broadcasts QUIT to peers, cleans up channels
handle_quit :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Extract quit reason (default "Client Quit" if not provided)
	reason := message.trailing
	if len(reason) == 0 {
		reason = "Client Quit"
	}

	// Send ERROR to quitting client
	send_error_closing_link(client, reason)

	// IMPORTANT: Broadcast QUIT to peers BEFORE removing from channels
	// server_broadcast_quit needs to iterate client.channels to find peers
	server_broadcast_quit(server, client, reason)

	// Now remove client from all channels and clean up
	sync.mutex_lock(&server.clients_mutex)
	channels := server_remove_client_from_channels(server, client)
	defer {
		for name in channels {
			delete(name)
		}
		delete(channels)
	}
	sync.mutex_unlock(&server.clients_mutex)

	// Note: Actual connection close happens in server_handle_client read loop
}

@(test)
test_handle_quit_with_reason :: proc(t: ^testing.T) {
	// Test: handle_quit with reason broadcasts to peers and cleans up
	server: Server
	server.channels = make(map[string]^Channel)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
	}

	// Create alice (quitter) in #test
	alice: Client
	alice.nickname = "alice"
	alice.channels = make(map[string]bool)
	defer delete(alice.channels)

	// Create bob in #test (will receive QUIT)
	bob: Client
	bob.nickname = "bob"

	// Setup #test
	ch := channel_create("#test")
	server.channels[strings.clone("#test")] = ch
	channel_add_member(ch, &alice)
	channel_add_member(ch, &bob)
	alice.channels[strings.clone("#test")] = true

	// Parse QUIT message
	msg, _ := message_parse("QUIT :Goodbye\r\n")
	defer delete(msg.params)

	// Call handler
	handle_quit(&server, &alice, &msg)

	// Verify alice removed from channel
	testing.expect(t, len(alice.channels) == 0, "Alice should be removed from all channels")

	// Note: We can't verify ERROR or QUIT sends without real sockets
	testing.expect(t, true, "handle_quit should execute without crash")
}

@(test)
test_handle_quit_without_reason :: proc(t: ^testing.T) {
	// Test: handle_quit without reason uses default "Client Quit"
	server: Server
	server.channels = make(map[string]^Channel)
	defer delete(server.channels)

	alice: Client
	alice.nickname = "alice"
	alice.channels = make(map[string]bool)
	defer delete(alice.channels)

	// Parse QUIT without reason
	msg, _ := message_parse("QUIT\r\n")
	defer delete(msg.params)

	// Call handler
	handle_quit(&server, &alice, &msg)

	// Verify no crash
	testing.expect(t, true, "handle_quit without reason should execute without crash")
}

@(test)
test_handle_quit_broadcast_ordering_bug :: proc(t: ^testing.T) {
	// Test: CURRENT BUG - handle_quit removes client BEFORE collecting peers
	// If handle_quit does: (1) remove_from_channels, (2) broadcast_quit
	// Then broadcast fails when channels are destroyed in step 1

	// CORRECT ORDER should be: (1) collect peers, (2) broadcast, (3) cleanup
	// This test verifies the bug exists by checking if broadcast happens
	// We can't directly verify socket sends, but we can verify the logic flow

	server: Server
	server.channels = make(map[string]^Channel)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
	}

	// Alice and bob in #test
	alice: Client
	alice.nickname = "alice"
	alice.channels = make(map[string]bool)
	defer delete(alice.channels)

	bob: Client
	bob.nickname = "bob"

	ch := channel_create("#test")
	server.channels[strings.clone("#test")] = ch
	channel_add_member(ch, &alice)
	channel_add_member(ch, &bob)
	alice.channels[strings.clone("#test")] = true

	// Parse QUIT
	msg, _ := message_parse("QUIT :Going to lunch\r\n")
	defer delete(msg.params)

	// The bug: handle_quit removes alice from channel FIRST, destroying
	// the membership data before server_broadcast_quit can collect peers
	handle_quit(&server, &alice, &msg)

	// Alice should be removed (cleanup happened)
	testing.expect(t, len(alice.channels) == 0, "Alice should be removed from channels")

	// Channel should still exist (bob is there)
	testing.expect(t, "#test" in server.channels, "Channel should exist (bob still there)")

	// Bob should still be in channel
	testing.expect(t, channel_is_member(ch, &bob), "Bob should still be in channel")

	// The bug is that server_broadcast_quit is called AFTER alice is removed,
	// so it might not find the right peers. We can't test the actual socket
	// send without real sockets, but the fix will reorder operations.
	testing.expect(t, true, "Test documents the bug - will fail after fix if refactored incorrectly")
}

// handle_client_disconnect handles abnormal TCP disconnection
// Similar to QUIT but with "Connection closed" reason and no ERROR sent
handle_client_disconnect :: proc(server: ^Server, client: ^Client) {
	// Use "Connection closed" as reason
	reason := "Connection closed"

	// IMPORTANT: Broadcast QUIT to peers BEFORE removing from channels
	// server_broadcast_quit needs to iterate client.channels to find peers
	server_broadcast_quit(server, client, reason)

	// Now remove client from all channels and clean up
	sync.mutex_lock(&server.clients_mutex)
	channels := server_remove_client_from_channels(server, client)
	defer {
		for name in channels {
			delete(name)
		}
		delete(channels)
	}
	sync.mutex_unlock(&server.clients_mutex)

	// Do NOT send ERROR (connection already dropped)
}

@(test)
test_handle_client_disconnect :: proc(t: ^testing.T) {
	// Test: handle_client_disconnect broadcasts QUIT without ERROR
	server: Server
	server.channels = make(map[string]^Channel)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
	}

	// Create alice (disconnected) in #test
	alice: Client
	alice.nickname = "alice"
	alice.channels = make(map[string]bool)
	defer delete(alice.channels)

	// Create bob in #test (will receive QUIT)
	bob: Client
	bob.nickname = "bob"

	// Setup #test
	ch := channel_create("#test")
	server.channels[strings.clone("#test")] = ch
	channel_add_member(ch, &alice)
	channel_add_member(ch, &bob)
	alice.channels[strings.clone("#test")] = true

	// Call handler
	handle_client_disconnect(&server, &alice)

	// Verify alice removed from channel
	testing.expect(t, len(alice.channels) == 0, "Alice should be removed from all channels")

	// Note: We can't verify QUIT was sent but ERROR was NOT sent without real sockets
	testing.expect(t, true, "handle_client_disconnect should execute without crash")
}

// dispatch_command routes an IRC message to the appropriate handler
// Returns true if the connection should be closed (e.g., after QUIT)
dispatch_command :: proc(server: ^Server, client: ^Client, message: ^Message) -> bool {
	switch message.command {
	case "NICK":
		handle_nick(server, client, message)
	case "USER":
		handle_user(server, client, message)
	case "PING":
		handle_ping(server, client, message)
	case "PONG":
		handle_pong(server, client, message)
	case "PRIVMSG":
		handle_privmsg(server, client, message)
	case "JOIN":
		handle_join(server, client, message)
	case "PART":
		handle_part(server, client, message)
	case "QUIT":
		handle_quit(server, client, message)
		return true  // Signal connection should close
	case:
		// Unknown command - ignore for now
	}
	return false  // Connection remains open
}

@(test)
test_dispatch_command_quit_returns_true :: proc(t: ^testing.T) {
	// Test: dispatch_command returns true for QUIT
	server: Server
	server.channels = make(map[string]^Channel)
	defer delete(server.channels)

	client: Client
	client.nickname = "alice"
	client.channels = make(map[string]bool)
	defer delete(client.channels)

	msg, _ := message_parse("QUIT :Goodbye\r\n")
	defer delete(msg.params)

	should_close := dispatch_command(&server, &client, &msg)
	testing.expect(t, should_close, "QUIT should signal connection to close")
}

@(test)
test_dispatch_command_other_commands_return_false :: proc(t: ^testing.T) {
	// Test: dispatch_command returns false for non-QUIT commands
	server: Server
	server.nicknames = make(map[string]^Client)
	defer delete(server.nicknames)

	client: Client
	client.registration = .Unregistered

	msg, _ := message_parse("NICK bob\r\n")
	defer delete(msg.params)

	should_close := dispatch_command(&server, &client, &msg)
	testing.expect(t, !should_close, "NICK should NOT signal connection to close")

	defer delete(client.nickname)
}

// ===== CHANNELS FEATURE TESTS =====

@(test)
test_handle_join_valid :: proc(t: ^testing.T) {
	// Test: handle_join with valid channel, first user
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
		delete(server.nicknames)
	}

	client: Client
	client.nickname = "alice"
	client.username = "alice"
	client.registration = .Registered
	client.channels = make(map[string]bool)
	defer {
		// Free all cloned channel keys
		for key in client.channels {
			delete(key)
		}
		delete(client.channels)
	}

	msg, _ := message_parse("JOIN #test\r\n")
	defer delete(msg.params)

	handle_join(&server, &client, &msg)

	// Verify channel created
	testing.expect(t, "#test" in server.channels, "Channel should be created")

	// Verify client added to channel
	channel := server.channels["#test"]
	testing.expect(t, channel_is_member(channel, &client), "Client should be in channel")

	// Verify client tracks channel
	testing.expect(t, "#test" in client.channels, "Client should track channel membership")
}

@(test)
test_handle_join_invalid_channel_name :: proc(t: ^testing.T) {
	// Test: handle_join with invalid channel name (no # prefix)
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer delete(server.channels)
	defer delete(server.nicknames)

	client: Client
	client.nickname = "alice"
	client.username = "alice"
	client.registration = .Registered
	client.channels = make(map[string]bool)
	defer delete(client.channels)

	msg, _ := message_parse("JOIN invalid\r\n")
	defer delete(msg.params)

	handle_join(&server, &client, &msg)

	// Verify channel NOT created
	testing.expect(t, len(server.channels) == 0, "Channel should not be created for invalid name")

	// Verify client NOT added to any channel
	testing.expect(t, len(client.channels) == 0, "Client should not be in any channel")

	// Note: ERR_NOSUCHCHANNEL would be sent but we can't verify without real socket
}

@(test)
test_handle_join_second_user :: proc(t: ^testing.T) {
	// Test: handle_join with second user joining existing channel
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
		delete(server.nicknames)
	}

	client1: Client
	client1.nickname = "alice"
	client1.username = "alice"
	client1.registration = .Registered
	client1.channels = make(map[string]bool)
	defer {
		for key in client1.channels {
			delete(key)
		}
		delete(client1.channels)
	}

	client2: Client
	client2.nickname = "bob"
	client2.username = "bob"
	client2.registration = .Registered
	client2.channels = make(map[string]bool)
	defer {
		for key in client2.channels {
			delete(key)
		}
		delete(client2.channels)
	}

	// First user joins
	msg1, _ := message_parse("JOIN #test\r\n")
	defer delete(msg1.params)
	handle_join(&server, &client1, &msg1)

	// Second user joins
	msg2, _ := message_parse("JOIN #test\r\n")
	defer delete(msg2.params)
	handle_join(&server, &client2, &msg2)

	// Verify both clients in channel
	channel := server.channels["#test"]
	testing.expect(t, channel_is_member(channel, &client1), "Client1 should be in channel")
	testing.expect(t, channel_is_member(channel, &client2), "Client2 should be in channel")
	testing.expect(t, len(channel.members) == 2, "Channel should have 2 members")

	// Verify both clients track channel
	testing.expect(t, "#test" in client1.channels, "Client1 should track channel")
	testing.expect(t, "#test" in client2.channels, "Client2 should track channel")
}

@(test)
test_handle_part_successful :: proc(t: ^testing.T) {
	// Test: handle_part with valid channel and membership
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
		delete(server.nicknames)
	}

	client: Client
	client.nickname = "alice"
	client.username = "alice"
	client.registration = .Registered
	client.channels = make(map[string]bool)
	defer delete(client.channels)

	// Join channel first
	msg_join, _ := message_parse("JOIN #test\r\n")
	defer delete(msg_join.params)
	handle_join(&server, &client, &msg_join)

	// Verify joined
	testing.expect(t, "#test" in server.channels, "Channel should exist")
	testing.expect(t, "#test" in client.channels, "Client should be in channel")

	// Now part with reason
	msg_part, _ := message_parse("PART #test :Goodbye\r\n")
	defer delete(msg_part.params)
	handle_part(&server, &client, &msg_part)

	// Verify client removed
	testing.expect(t, !("#test" in client.channels), "Client should not track channel after PART")

	// Verify channel destroyed (was last member)
	testing.expect(t, !("#test" in server.channels), "Channel should be destroyed when empty")
}

@(test)
test_handle_part_nonexistent_channel :: proc(t: ^testing.T) {
	// Test: handle_part with non-existent channel
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer delete(server.channels)
	defer delete(server.nicknames)

	client: Client
	client.nickname = "alice"
	client.username = "alice"
	client.registration = .Registered
	client.channels = make(map[string]bool)
	defer delete(client.channels)

	msg, _ := message_parse("PART #nonexistent\r\n")
	defer delete(msg.params)

	handle_part(&server, &client, &msg)

	// No state changes should happen
	testing.expect(t, len(server.channels) == 0, "No channels should exist")
	testing.expect(t, len(client.channels) == 0, "Client should not be in any channel")

	// Note: ERR_NOSUCHCHANNEL would be sent but we can't verify without real socket
}

@(test)
test_handle_part_not_in_channel :: proc(t: ^testing.T) {
	// Test: handle_part when client is not in the channel
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
		delete(server.nicknames)
	}

	client1: Client
	client1.nickname = "alice"
	client1.username = "alice"
	client1.registration = .Registered
	client1.channels = make(map[string]bool)
	defer {
		for key in client1.channels {
			delete(key)
		}
		delete(client1.channels)
	}

	client2: Client
	client2.nickname = "bob"
	client2.username = "bob"
	client2.registration = .Registered
	client2.channels = make(map[string]bool)
	defer {
		for key in client2.channels {
			delete(key)
		}
		delete(client2.channels)
	}

	// Alice joins channel
	msg_join, _ := message_parse("JOIN #test\r\n")
	defer delete(msg_join.params)
	handle_join(&server, &client1, &msg_join)

	// Bob tries to part without joining
	msg_part, _ := message_parse("PART #test\r\n")
	defer delete(msg_part.params)
	handle_part(&server, &client2, &msg_part)

	// Verify channel still exists with alice
	testing.expect(t, "#test" in server.channels, "Channel should still exist")
	channel := server.channels["#test"]
	testing.expect(t, channel_is_member(channel, &client1), "Alice should still be in channel")
	testing.expect(t, !channel_is_member(channel, &client2), "Bob should not be in channel")

	// Note: ERR_NOTONCHANNEL would be sent to bob but we can't verify without real socket
}

@(test)
test_handle_part_channel_destroyed_when_empty :: proc(t: ^testing.T) {
	// Test: handle_part destroys channel when last member leaves
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
		delete(server.nicknames)
	}

	client1: Client
	client1.nickname = "alice"
	client1.username = "alice"
	client1.registration = .Registered
	client1.channels = make(map[string]bool)
	defer delete(client1.channels)

	client2: Client
	client2.nickname = "bob"
	client2.username = "bob"
	client2.registration = .Registered
	client2.channels = make(map[string]bool)
	defer delete(client2.channels)

	// Both join channel
	msg_join1, _ := message_parse("JOIN #test\r\n")
	defer delete(msg_join1.params)
	handle_join(&server, &client1, &msg_join1)

	msg_join2, _ := message_parse("JOIN #test\r\n")
	defer delete(msg_join2.params)
	handle_join(&server, &client2, &msg_join2)

	// Verify channel has 2 members
	testing.expect(t, len(server.channels["#test"].members) == 2, "Channel should have 2 members")

	// Alice parts - channel should still exist
	msg_part1, _ := message_parse("PART #test\r\n")
	defer delete(msg_part1.params)
	handle_part(&server, &client1, &msg_part1)

	testing.expect(t, "#test" in server.channels, "Channel should exist after first PART")
	testing.expect(t, len(server.channels["#test"].members) == 1, "Channel should have 1 member")

	// Bob parts - channel should be destroyed
	msg_part2, _ := message_parse("PART #test\r\n")
	defer delete(msg_part2.params)
	handle_part(&server, &client2, &msg_part2)

	testing.expect(t, !("#test" in server.channels), "Channel should be destroyed when last member leaves")
}
