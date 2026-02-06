package irc

import "core:net"
import "core:sync"
import "core:time"
import "core:testing"
import "core:fmt"
import "core:thread"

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
	server.host = host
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
	delete(server.nicknames)

	// Destroy all channels
	for name, channel in server.channels {
		channel_destroy(channel)
	}
	delete(server.channels)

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

	// Read loop
	buffer: [512]byte
	for {
		bytes_read, recv_err := net.recv_tcp(socket, buffer[:])
		if recv_err != nil || bytes_read == 0 {
			break
		}

		// Parse message
		raw := string(buffer[:bytes_read])
		msg, ok := message_parse(raw)
		if !ok {
			continue
		}
		defer message_destroy(&msg)

		// Dispatch to handler
		dispatch_command(server, client, &msg)
	}

	// Cleanup
	sync.mutex_lock(&server.clients_mutex)
	delete_key(&server.clients, socket)
	if len(client.nickname) > 0 {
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

	// Register the nickname
	server.nicknames[nickname] = client
	return true
}

@(test)
test_server_register_nickname :: proc(t: ^testing.T) {
	server: Server
	server.nicknames = make(map[string]^Client)
	defer delete(server.nicknames)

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

// server_unregister_client removes a client from the server
server_unregister_client :: proc(server: ^Server, client: ^Client) {
	// Stub - not part of Connection feature
	sync.mutex_lock(&server.clients_mutex)
	delete_key(&server.clients, client.socket)
	if len(client.nickname) > 0 {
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
		for name, ch in server.channels {
			channel_destroy(ch)
		}
		delete(server.channels)
	}

	// Create channel with 3 members
	channel := channel_create("#test")
	server.channels["#test"] = channel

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
		for name, ch in server.channels {
			channel_destroy(ch)
		}
		delete(server.channels)
	}

	// Create channel with 2 members
	channel := channel_create("#test")
	server.channels["#test"] = channel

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
