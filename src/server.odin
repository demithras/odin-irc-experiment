package irc

import "core:net"
import "core:sync"
import "core:time"
import "core:testing"
import "core:fmt"
import "core:thread"
import "core:strings"

// Server represents the IRC server instance
Server :: struct {
	host:             string,
	port:             int,
	listener:         net.TCP_Socket,
	clients:          map[net.TCP_Socket]^Client,
	nicknames:        map[string]^Client, // Track registered nicknames
	channels:         map[string]^Channel, // Track active channels
	running:          bool,
	clients_mutex:    sync.Mutex,
	created_time:     time.Time,
}

// Client_Thread_Data holds data passed to client handler threads
Client_Thread_Data :: struct {
	server: ^Server,
	socket: net.TCP_Socket,
}

// server_create creates a new IRC server instance
server_create :: proc(host: string, port: int) -> ^Server {
	server := new(Server)
	server.host = strings.clone(host)
	server.port = port
	server.clients = make(map[net.TCP_Socket]^Client)
	server.nicknames = make(map[string]^Client)
	server.channels = make(map[string]^Channel)
	server.running = false
	server.created_time = time.now()
	return server
}

// server_destroy cleans up server resources
server_destroy :: proc(server: ^Server) {
	// Close all client connections
	for socket, client in server.clients {
		client_destroy(client)
		net.close(socket)
	}
	delete(server.clients)

	// Free all cloned nickname keys
	for key in server.nicknames {
		delete(key)
	}
	delete(server.nicknames)

	// Destroy all channels and free cloned keys
	for key, channel in server.channels {
		channel_destroy(channel)
		delete(key)
	}
	delete(server.channels)

	delete(server.host)
	free(server)
}

// server_run starts the main server loop
server_run :: proc(server: ^Server) {
	// Bind and listen on port
	endpoint := net.Endpoint{
		address = net.IP4_Address{0, 0, 0, 0},
		port = server.port,
	}

	listen_socket, listen_err := net.listen_tcp(endpoint)
	if listen_err != nil {
		fmt.eprintln("Failed to listen:", listen_err)
		return
	}
	defer net.close(listen_socket)

	server.listener = listen_socket
	server.running = true

	fmt.printf("Server listening on %s:%d\n", server.host, server.port)

	// Accept connections loop
	server_accept_connections(server)
}

// server_accept_connections listens for and accepts new client connections
server_accept_connections :: proc(server: ^Server) {
	for server.running {
		client_socket, client_endpoint, accept_err := net.accept_tcp(server.listener)
		if accept_err != nil {
			fmt.eprintln("Accept error:", accept_err)
			continue
		}

		fmt.printf("Client connected from %v\n", client_endpoint)

		// Handle client in new thread to support multiple concurrent connections
		thread_data := new(Client_Thread_Data)
		thread_data.server = server
		thread_data.socket = client_socket
		thread.create_and_start_with_data(thread_data, client_thread_proc)
	}
}

// client_thread_proc is the thread procedure for handling a client connection
client_thread_proc :: proc(raw_data: rawptr) {
	data := cast(^Client_Thread_Data)raw_data
	server_handle_client(data.server, data.socket)
	free(data)
}

// server_handle_client handles a single client connection
server_handle_client :: proc(server: ^Server, socket: net.TCP_Socket) {
	// Create client
	hostname := "localhost" // Simplified
	client := client_create(socket, hostname)
	defer client_destroy(client)

	// Add to server's client map
	sync.mutex_lock(&server.clients_mutex)
	server.clients[socket] = client
	sync.mutex_unlock(&server.clients_mutex)

	// Persistent buffer to accumulate data across recv calls
	persistent_buffer: [dynamic]byte
	defer delete(persistent_buffer)

	// Read loop
	recv_buffer: [512]byte
	for {
		bytes_read, recv_err := net.recv_tcp(socket, recv_buffer[:])
		if recv_err != nil || bytes_read == 0 {
			// Connection dropped - handle abnormal disconnect
			handle_client_disconnect(server, client)
			break
		}

		// Append new data to persistent buffer
		for i := 0; i < bytes_read; i += 1 {
			append(&persistent_buffer, recv_buffer[i])
		}

		// Extract all complete messages
		buffer_str := string(persistent_buffer[:])
		messages, remainder := buffer_extract_messages(buffer_str)
		defer delete(messages)

		// Process each complete message
		should_close := false
		for msg_str in messages {
			msg, ok := message_parse(msg_str)
			if !ok {
				continue
			}
			defer message_destroy(&msg)

			// Dispatch to handler
			if dispatch_command(server, client, &msg) {
				should_close = true
				break  // Exit message loop after QUIT
			}
		}

		// If QUIT was received, exit read loop
		if should_close {
			break
		}

		// Keep only the partial message for next iteration
		clear(&persistent_buffer)
		for i := 0; i < len(remainder); i += 1 {
			append(&persistent_buffer, remainder[i])
		}
	}

	// Cleanup
	sync.mutex_lock(&server.clients_mutex)
	delete_key(&server.clients, socket)
	if len(client.nickname) > 0 {
		// Free the cloned nickname key before removing from map
		for key, value in server.nicknames {
			if value == client {
				delete(key)
				break
			}
		}
		delete_key(&server.nicknames, client.nickname)
	}
	sync.mutex_unlock(&server.clients_mutex)

	net.close(socket)
}

// server_register_nickname attempts to register a nickname for a client
// Returns true if successful, false if nickname is already taken
server_register_nickname :: proc(server: ^Server, client: ^Client, nickname: string) -> bool {
	sync.mutex_lock(&server.clients_mutex)
	defer sync.mutex_unlock(&server.clients_mutex)

	// Check if nickname already exists
	if nickname in server.nicknames {
		return false
	}

	// Register the nickname (clone to ensure key persists)
	server.nicknames[strings.clone(nickname)] = client
	return true
}

// server_find_client_by_nickname looks up a client by their nickname
// Returns (client, true) if found, (nil, false) if not found
server_find_client_by_nickname :: proc(server: ^Server, nickname: string) -> (^Client, bool) {
	sync.mutex_lock(&server.clients_mutex)
	defer sync.mutex_unlock(&server.clients_mutex)

	client, found := server.nicknames[nickname]
	return client, found
}

@(test)
test_server_find_client_by_nickname_found :: proc(t: ^testing.T) {
	// Test: find client by registered nickname
	server: Server
	server.nicknames = make(map[string]^Client)
	defer {
		for key in server.nicknames {
			delete(key)
		}
		delete(server.nicknames)
	}

	client: Client
	client.nickname = "alice"

	// Register nickname
	server.nicknames[strings.clone("alice")] = &client

	// Find client
	found_client, ok := server_find_client_by_nickname(&server, "alice")
	testing.expect(t, ok, "Should find registered nickname")
	testing.expect(t, found_client == &client, "Should return correct client pointer")
}

@(test)
test_server_find_client_by_nickname_not_found :: proc(t: ^testing.T) {
	// Test: find non-existent nickname
	server: Server
	server.nicknames = make(map[string]^Client)
	defer delete(server.nicknames)

	// Try to find non-existent nickname
	found_client, ok := server_find_client_by_nickname(&server, "nonexistent")
	testing.expect(t, !ok, "Should not find non-existent nickname")
	testing.expect(t, found_client == nil, "Should return nil for not found")
}

@(test)
test_server_register_nickname :: proc(t: ^testing.T) {
	server: Server
	server.nicknames = make(map[string]^Client)
	defer {
		// Free all cloned keys
		for key in server.nicknames {
			delete(key)
		}
		delete(server.nicknames)
	}

	client1: Client
	client1.nickname = "alice"

	// Register new nickname - should succeed
	result1 := server_register_nickname(&server, &client1, "alice")
	testing.expect(t, result1, "Registering new nickname should succeed")
	testing.expect(t, server.nicknames["alice"] == &client1, "Nickname should be mapped to client")

	// Try to register same nickname with different client - should fail
	client2: Client
	client2.nickname = "alice"
	result2 := server_register_nickname(&server, &client2, "alice")
	testing.expect(t, !result2, "Registering duplicate nickname should fail")
	testing.expect(t, server.nicknames["alice"] == &client1, "Original client should keep nickname")
}

@(test)
test_server_register_nickname_string_lifetime :: proc(t: ^testing.T) {
	// Test: nickname map key should persist after source string is overwritten
	server: Server
	server.nicknames = make(map[string]^Client)
	defer {
		// Free all cloned keys
		for key in server.nicknames {
			delete(key)
		}
		delete(server.nicknames)
	}

	client1: Client
	client1.nickname = "alice"

	// Register nickname from a local buffer
	buffer: [32]byte
	copy(buffer[:], "alice")
	nickname_str := string(buffer[:5])
	result1 := server_register_nickname(&server, &client1, nickname_str)
	testing.expect(t, result1, "Registering nickname should succeed")

	// Overwrite the buffer (simulating string source being reused)
	for i := 0; i < 32; i += 1 {
		buffer[i] = 'x'
	}

	// Try to register the same nickname again (should fail because it's already taken)
	client2: Client
	client2.nickname = "alice"
	buffer2: [32]byte
	copy(buffer2[:], "alice")
	nickname_str2 := string(buffer2[:5])
	result2 := server_register_nickname(&server, &client2, nickname_str2)
	testing.expect(t, !result2, "Registering duplicate nickname should fail even after original buffer overwritten")
}

// server_unregister_client removes a client from the server
server_unregister_client :: proc(server: ^Server, client: ^Client) {
	// Stub - not part of Connection feature
	sync.mutex_lock(&server.clients_mutex)
	delete_key(&server.clients, client.socket)
	if len(client.nickname) > 0 {
		// Free the cloned nickname key before removing from map
		for key, value in server.nicknames {
			if value == client {
				delete(key)
				break
			}
		}
		delete_key(&server.nicknames, client.nickname)
	}
	sync.mutex_unlock(&server.clients_mutex)
}

// server_broadcast_to_channel sends a message to all clients in a channel
// If exclude is provided, that client will not receive the message
server_broadcast_to_channel :: proc(server: ^Server, channel_name: string, message: string, exclude: ^Client = nil) {
	// Note: Caller must hold clients_mutex
	// Look up channel
	channel, exists := server.channels[channel_name]
	if !exists {
		return
	}

	// Send to all members except exclude
	for member in channel.members {
		if exclude != nil && member == exclude {
			continue
		}
		client_send(member, message)
	}
}

@(test)
test_server_broadcast_to_channel :: proc(t: ^testing.T) {
	// Test: server_broadcast_to_channel sends to all members
	server: Server
	server.channels = make(map[string]^Channel)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
	}

	// Create channel with 3 members
	channel := channel_create("#test")
	server.channels[strings.clone("#test")] = channel

	client1: Client
	client1.nickname = "alice"
	channel_add_member(channel, &client1)

	client2: Client
	client2.nickname = "bob"
	channel_add_member(channel, &client2)

	client3: Client
	client3.nickname = "charlie"
	channel_add_member(channel, &client3)

	// Broadcast to all members
	server_broadcast_to_channel(&server, "#test", "test message", nil)

	// Note: We can't verify actual sends without real sockets,
	// but we verify the code runs without panics and all members are present
	testing.expect(t, len(channel.members) == 3, "Channel should have 3 members")
	testing.expect(t, channel_is_member(channel, &client1), "Client1 should be in channel")
	testing.expect(t, channel_is_member(channel, &client2), "Client2 should be in channel")
	testing.expect(t, channel_is_member(channel, &client3), "Client3 should be in channel")
}

@(test)
test_server_broadcast_to_channel_with_exclude :: proc(t: ^testing.T) {
	// Test: server_broadcast_to_channel respects exclude parameter
	server: Server
	server.channels = make(map[string]^Channel)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
	}

	// Create channel with 2 members
	channel := channel_create("#test")
	server.channels[strings.clone("#test")] = channel

	client1: Client
	client1.nickname = "alice"
	channel_add_member(channel, &client1)

	client2: Client
	client2.nickname = "bob"
	channel_add_member(channel, &client2)

	// Broadcast excluding client1
	server_broadcast_to_channel(&server, "#test", "test message", &client1)

	// Note: We can't verify that client1 didn't receive the message without real sockets,
	// but we verify the channel structure is correct
	testing.expect(t, channel_is_member(channel, &client1), "Client1 should still be in channel")
	testing.expect(t, channel_is_member(channel, &client2), "Client2 should be in channel")
}

// server_remove_client_from_channels removes a client from all channels and destroys empty channels
// Returns list of channels the client was in (for QUIT broadcast)
// Caller must delete returned array
server_remove_client_from_channels :: proc(server: ^Server, client: ^Client) -> [dynamic]string {
	// Collect channel names for return (clone so they survive key cleanup)
	channel_names := make([dynamic]string)

	// Iterate over all channels client is in
	for channel_name in client.channels {
		// Clone for return array (C2: caller owns these strings)
		append(&channel_names, strings.clone(channel_name))

		// Look up channel in server
		channel, exists := server.channels[channel_name]
		if !exists {
			continue
		}

		// Remove client from channel
		channel_empty := channel_remove_member(channel, client)

		// Destroy channel if empty
		if channel_empty {
			channel_destroy(channel)
			// C1: Find the key, remove from map, THEN free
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

	// Clear client's channel membership map
	for key in client.channels {
		delete(key)
	}
	clear(&client.channels)

	return channel_names
}

@(test)
test_server_remove_client_from_channels :: proc(t: ^testing.T) {
	// Test: removes client from all channels and destroys empty channels
	server: Server
	server.channels = make(map[string]^Channel)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
	}

	// Create client in 2 channels
	client: Client
	client.nickname = "alice"
	client.channels = make(map[string]bool)
	defer delete(client.channels)

	// Create channel #test1 with alice only
	ch1 := channel_create("#test1")
	server.channels[strings.clone("#test1")] = ch1
	channel_add_member(ch1, &client)
	client.channels[strings.clone("#test1")] = true

	// Create channel #test2 with alice and bob
	ch2 := channel_create("#test2")
	server.channels[strings.clone("#test2")] = ch2
	channel_add_member(ch2, &client)
	client.channels[strings.clone("#test2")] = true

	bob: Client
	bob.nickname = "bob"
	channel_add_member(ch2, &bob)

	// Verify initial state
	testing.expect(t, len(client.channels) == 2, "Client should be in 2 channels")
	testing.expect(t, len(server.channels) == 2, "Server should have 2 channels")

	// Remove alice from all channels
	removed_channels := server_remove_client_from_channels(&server, &client)
	defer {
		for name in removed_channels {
			delete(name)
		}
		delete(removed_channels)
	}

	// Verify client removed from all channels
	testing.expect(t, len(client.channels) == 0, "Client.channels should be cleared")
	testing.expect(t, len(removed_channels) == 2, "Should return 2 channel names")

	// Verify #test1 destroyed (was empty after alice left)
	testing.expect(t, !("#test1" in server.channels), "Empty channel #test1 should be destroyed")

	// Verify #test2 still exists (bob still there)
	testing.expect(t, "#test2" in server.channels, "Non-empty channel #test2 should exist")
	testing.expect(t, !channel_is_member(ch2, &client), "Alice should not be in #test2")
	testing.expect(t, channel_is_member(ch2, &bob), "Bob should still be in #test2")
}

@(test)
test_server_remove_client_repeated_cycles :: proc(t: ^testing.T) {
	// Test: repeated create-join-remove cycles don't corrupt memory (Bug: irc-udf)
	server: Server
	server.channels = make(map[string]^Channel)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
	}

	// Run 5 cycles of: create client, create channel, join, remove, destroy
	for i := 0; i < 5; i += 1 {
		client := new(Client)
		client.nickname = strings.clone("stress")
		client.channels = make(map[string]bool)

		// Create channel and add client
		ch := channel_create("#stress")
		server.channels[strings.clone("#stress")] = ch
		channel_add_member(ch, client)
		client.channels[strings.clone("#stress")] = true

		// Remove client from all channels
		removed := server_remove_client_from_channels(&server, client)

		// Verify returned strings are valid (C2: not dangling)
		testing.expect(t, len(removed) == 1, "Should return 1 channel name")
		if len(removed) > 0 {
			testing.expect(t, removed[0] == "#stress", "Returned name should match")
		}

		// Free returned cloned strings and array (C2: caller frees)
		for name in removed {
			delete(name)
		}
		delete(removed)

		// Verify cleanup
		testing.expect(t, len(client.channels) == 0, "Client channels should be empty")
		testing.expect(t, len(server.channels) == 0, "Server channels should be empty after cycle")

		// Destroy client (C4: safe after cleanup)
		client_destroy(client)
	}

	testing.expect(t, true, "Survived 5 create-join-remove cycles without crash")
}

// server_broadcast_quit broadcasts QUIT message to all peers across all channels
// Deduplicates so each peer receives only one QUIT even if in multiple shared channels
// Caller must NOT have already removed client from channels - this proc collects peers
server_broadcast_quit :: proc(server: ^Server, client: ^Client, reason: string) {
	// Collect unique set of peers across all channels client is in
	unique_peers := make(map[^Client]bool)
	defer delete(unique_peers)

	// Lock mutex to safely access client.channels and server.channels
	sync.mutex_lock(&server.clients_mutex)
	for channel_name in client.channels {
		channel, exists := server.channels[channel_name]
		if !exists {
			continue
		}

		// Add all members to unique set (excluding quitting client)
		for member in channel.members {
			if member != client {
				unique_peers[member] = true
			}
		}
	}
	sync.mutex_unlock(&server.clients_mutex)

	// Format QUIT message: :<nick>!<nick>@localhost QUIT :<reason>
	quit_msg: Message
	quit_msg.prefix = fmt.aprintf("%s!%s@localhost", client.nickname, client.nickname)
	defer delete(quit_msg.prefix)
	quit_msg.command = "QUIT"
	quit_msg.trailing = reason

	formatted := message_format(&quit_msg)
	defer delete(formatted)

	// Send to each unique peer
	for peer in unique_peers {
		client_send(peer, formatted)
	}
}

@(test)
test_server_broadcast_quit_deduplication :: proc(t: ^testing.T) {
	// Test: deduplicates peers across multiple shared channels
	server: Server
	server.channels = make(map[string]^Channel)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
	}

	// Create alice (quitter) in 2 channels
	alice: Client
	alice.nickname = "alice"
	alice.channels = make(map[string]bool)
	defer delete(alice.channels)

	// Create bob in both channels (should only receive 1 QUIT)
	bob: Client
	bob.nickname = "bob"

	// Create charlie in only #test1
	charlie: Client
	charlie.nickname = "charlie"

	// Setup #test1 with alice, bob, charlie
	ch1 := channel_create("#test1")
	server.channels[strings.clone("#test1")] = ch1
	channel_add_member(ch1, &alice)
	channel_add_member(ch1, &bob)
	channel_add_member(ch1, &charlie)
	alice.channels[strings.clone("#test1")] = true

	// Setup #test2 with alice, bob
	ch2 := channel_create("#test2")
	server.channels[strings.clone("#test2")] = ch2
	channel_add_member(ch2, &alice)
	channel_add_member(ch2, &bob)
	alice.channels[strings.clone("#test2")] = true

	// Broadcast QUIT (bob should only be counted once despite being in 2 channels)
	server_broadcast_quit(&server, &alice, "Client Quit")

	// Note: We can't verify actual socket sends, but we verify no crash
	testing.expect(t, true, "server_broadcast_quit should execute without crash")

	// Cleanup alice's channel keys
	for key in alice.channels {
		delete(key)
	}
}

@(test)
test_server_broadcast_quit_before_removal :: proc(t: ^testing.T) {
	// Test: server_broadcast_quit works when called BEFORE removing from channels
	// This is the FIX: broadcast collects peers from client.channels before cleanup
	server: Server
	server.channels = make(map[string]^Channel)
	defer {
		for key, ch in server.channels {
			channel_destroy(ch)
			delete(key)
		}
		delete(server.channels)
	}

	// Create alice and bob in #test
	alice: Client
	alice.nickname = "alice"
	alice.channels = make(map[string]bool)
	defer delete(alice.channels)

	bob: Client
	bob.nickname = "bob"

	// Setup #test with both users
	ch := channel_create("#test")
	server.channels[strings.clone("#test")] = ch
	channel_add_member(ch, &alice)
	channel_add_member(ch, &bob)
	alice.channels[strings.clone("#test")] = true

	// CORRECT ORDER: Broadcast BEFORE removing from channels
	server_broadcast_quit(&server, &alice, "Client Quit")

	// Now remove alice (this is the cleanup step)
	removed_channels := server_remove_client_from_channels(&server, &alice)
	defer {
		for name in removed_channels {
			delete(name)
		}
		delete(removed_channels)
	}

	// Bob should still be in channel (alice removed)
	testing.expect(t, "#test" in server.channels, "Channel should still exist (bob is there)")
	testing.expect(t, channel_is_member(ch, &bob), "Bob should still be in channel")
	testing.expect(t, !channel_is_member(ch, &alice), "Alice should be removed from channel")
	testing.expect(t, len(alice.channels) == 0, "Alice.channels should be cleared")
}

// buffer_extract_messages extracts all complete IRC messages from a buffer
// Returns array of complete messages and any remaining partial data
// Caller must delete returned arrays
buffer_extract_messages :: proc(buffer: string) -> (messages: [dynamic]string, remainder: string) {
	messages = make([dynamic]string)

	if len(buffer) == 0 {
		return messages, ""
	}

	rest := buffer
	for {
		// Look for CRLF
		idx := -1
		for i := 0; i < len(rest) - 1; i += 1 {
			if rest[i] == '\r' && rest[i+1] == '\n' {
				idx = i
				break
			}
		}

		// No more complete messages
		if idx == -1 {
			return messages, rest
		}

		// Extract complete message (including CRLF)
		complete_msg := rest[:idx+2]
		append(&messages, complete_msg)

		// Move to next message
		rest = rest[idx+2:]

		// No more data
		if len(rest) == 0 {
			return messages, ""
		}
	}

	return messages, ""
}

@(test)
test_buffer_extract_messages_multiple :: proc(t: ^testing.T) {
	// Test: Multiple complete messages in buffer are all extracted
	buffer := "NICK bob\r\nUSER bob 0 * :Bob User\r\n"
	messages, remainder := buffer_extract_messages(buffer)
	defer delete(messages)

	testing.expect(t, len(messages) == 2, "Should extract 2 complete messages")
	testing.expect(t, messages[0] == "NICK bob\r\n", "First message should be NICK command")
	testing.expect(t, messages[1] == "USER bob 0 * :Bob User\r\n", "Second message should be USER command")
	testing.expect(t, len(remainder) == 0, "No partial data should remain")
}

@(test)
test_buffer_extract_messages_partial :: proc(t: ^testing.T) {
	// Test: Partial message (no trailing \r\n) is returned as remainder
	buffer := "NICK alice\r\nUSER ali"
	messages, remainder := buffer_extract_messages(buffer)
	defer delete(messages)

	testing.expect(t, len(messages) == 1, "Should extract 1 complete message")
	testing.expect(t, messages[0] == "NICK alice\r\n", "Complete message should be extracted")
	testing.expect(t, remainder == "USER ali", "Partial message should be remainder")
}

@(test)
test_buffer_extract_messages_empty :: proc(t: ^testing.T) {
	// Test: Empty buffer returns empty results
	buffer := ""
	messages, remainder := buffer_extract_messages(buffer)
	defer delete(messages)

	testing.expect(t, len(messages) == 0, "Should extract 0 messages from empty buffer")
	testing.expect(t, len(remainder) == 0, "No remainder from empty buffer")
}

@(test)
test_buffer_extract_messages_only_partial :: proc(t: ^testing.T) {
	// Test: Buffer with only partial message (no \r\n at all)
	buffer := "NICK alice"
	messages, remainder := buffer_extract_messages(buffer)
	defer delete(messages)

	testing.expect(t, len(messages) == 0, "Should extract 0 complete messages")
	testing.expect(t, remainder == "NICK alice", "Entire buffer should be remainder")
}

@(test)
test_server_host_string_lifetime :: proc(t: ^testing.T) {
	// Test: server.host should persist after source buffer is overwritten
	buffer: [32]byte
	copy(buffer[:], "0.0.0.0")
	host_str := string(buffer[:7])

	server := server_create(host_str, 6667)
	defer server_destroy(server)

	// Overwrite buffer (simulating source string being reused/freed)
	for i := 0; i < 32; i += 1 {
		buffer[i] = 'x'
	}

	// server.host should still be "0.0.0.0" (not corrupted)
	testing.expect(t, server.host == "0.0.0.0", "Server host should survive buffer overwrite")
}
