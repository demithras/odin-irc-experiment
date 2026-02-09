package irc

import "core:testing"
import "core:fmt"
import "core:sync"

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
handle_ping :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// Stub - not part of Connection feature
}

// handle_privmsg processes the PRIVMSG command
handle_privmsg :: proc(server: ^Server, client: ^Client, message: ^Message) {
	// TODO: Validate message has recipient (param[0])
	// TODO: Validate message has text (param[1] or trailing)
	// TODO: Extract target from params[0]
	// TODO: Extract message text from params (handle both trailing and non-trailing)

	// TODO: Determine if target is channel (starts with #) or user
	// TODO: Channel path:
	//   - Look up channel in server.channels
	//   - If not exists → send_err_nosuchchannel
	//   - If exists, check client membership in channel.members
	//   - If not member → send_err_cannotsendtochan
	//   - If member → format PRIVMSG with sender prefix, broadcast to channel (exclude sender)

	// TODO: User path:
	//   - Look up target client by nickname (server_find_client_by_nickname)
	//   - If not found → send_err_nosuchnick
	//   - If found → format PRIVMSG with sender prefix, send to target client

	// TODO: Error cases:
	//   - No recipient (len(params) == 0) → send_err_norecipient
	//   - No text (len(params) < 2 && len(trailing) == 0) → send_err_notexttosend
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
		server.channels[channel_name] = channel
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
		delete_key(&server.channels, channel_name)
	}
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

// ===== CHANNELS FEATURE TESTS =====

@(test)
test_handle_join_valid :: proc(t: ^testing.T) {
	// Test: handle_join with valid channel, first user
	server: Server
	server.channels = make(map[string]^Channel)
	server.nicknames = make(map[string]^Client)
	defer {
		for name, ch in server.channels {
			channel_destroy(ch)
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
		for name, ch in server.channels {
			channel_destroy(ch)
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
		for name, ch in server.channels {
			channel_destroy(ch)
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
		for name, ch in server.channels {
			channel_destroy(ch)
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
		for name, ch in server.channels {
			channel_destroy(ch)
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
