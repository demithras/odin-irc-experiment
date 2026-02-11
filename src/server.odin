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
		for msg_str in messages {
			msg, ok := message_parse(msg_str)
			if !ok {
				continue
			}
			defer message_destroy(&msg)

			// Dispatch to handler
			dispatch_command(server, client, &msg)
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
	// TODO: Iterate over all channels in client.channels map
	// TODO: For each channel, remove client from channel.members
	// TODO: If channel becomes empty, destroy it and remove from server.channels
	// TODO: Return list of channel names the client was in
	// TODO: Clear client.channels map
	return make([dynamic]string)
}

// server_broadcast_quit broadcasts QUIT message to all peers across all channels
// Deduplicates so each peer receives only one QUIT even if in multiple shared channels
server_broadcast_quit :: proc(server: ^Server, client: ^Client, channels: []string, reason: string) {
	// TODO: Collect unique set of peers across all channels
	// TODO: Format QUIT message: :<nick>!<nick>@localhost QUIT :<reason>
	// TODO: Send formatted QUIT to each unique peer (exclude quitting client)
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
