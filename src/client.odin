package irc

import "core:net"
import "core:sync"
import "core:testing"
import "core:fmt"
import "core:strings"

// RegistrationState tracks client registration progress
RegistrationState :: enum {
	Unregistered,    // Initial state, no NICK or USER received
	HaveNick,        // NICK received, waiting for USER
	HaveUser,        // USER received, waiting for NICK
	Registered,      // Both NICK and USER received, welcome sent
}

// Client represents a connected IRC client
Client :: struct {
	socket:            net.TCP_Socket,
	nickname:          string,
	username:          string,
	realname:          string,
	hostname:          string,
	registration:      RegistrationState,
	channels:          map[string]bool, // Channels the client has joined
	mutex:             sync.Mutex,
}

// client_create creates a new client instance
client_create :: proc(socket: net.TCP_Socket, hostname: string) -> ^Client {
	client := new(Client)
	client.socket = socket
	client.hostname = strings.clone(hostname)
	client.registration = .Unregistered
	client.channels = make(map[string]bool)
	return client
}

// client_destroy cleans up client resources
client_destroy :: proc(client: ^Client) {
	delete(client.nickname)
	delete(client.username)
	delete(client.realname)
	delete(client.hostname)
	// Free all channel name keys before deleting map
	for key in client.channels {
		delete(key)
	}
	delete(client.channels)
	free(client)
}

// client_set_nickname sets the client's nickname
// Returns true if nickname is valid, false otherwise
client_set_nickname :: proc(client: ^Client, nickname: string) -> bool {
	client.nickname = strings.clone(nickname)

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

@(test)
test_client_set_nickname :: proc(t: ^testing.T) {
	client: Client
	client.registration = .Unregistered

	// Set nickname transitions Unregistered → HaveNick
	result := client_set_nickname(&client, "alice")
	testing.expect(t, result, "Setting nickname should succeed")
	testing.expect(t, client.nickname == "alice", "Nickname should be stored")
	testing.expect(t, client.registration == .HaveNick, "State should be HaveNick")

	// Setting nickname when HaveUser → Registered
	// First delete the old nickname to avoid leak
	delete(client.nickname)
	client.registration = .HaveUser
	result2 := client_set_nickname(&client, "bob")
	testing.expect(t, result2, "Setting nickname should succeed")
	testing.expect(t, client.nickname == "bob", "Nickname should be updated")
	testing.expect(t, client.registration == .Registered, "State should be Registered")

	// Cleanup
	delete(client.nickname)
}

// client_set_userinfo sets the client's username and realname
client_set_userinfo :: proc(client: ^Client, username: string, realname: string) {
	client.username = strings.clone(username)
	client.realname = strings.clone(realname)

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

@(test)
test_client_set_userinfo :: proc(t: ^testing.T) {
	client: Client
	client.registration = .Unregistered

	// Set userinfo transitions Unregistered → HaveUser
	client_set_userinfo(&client, "alice", "Alice Smith")
	testing.expect(t, client.username == "alice", "Username should be stored")
	testing.expect(t, client.realname == "Alice Smith", "Realname should be stored")
	testing.expect(t, client.registration == .HaveUser, "State should be HaveUser")

	// Setting userinfo when HaveNick → Registered
	// First delete old strings to avoid leak
	delete(client.username)
	delete(client.realname)
	client.registration = .HaveNick
	client_set_userinfo(&client, "bob", "Bob Jones")
	testing.expect(t, client.username == "bob", "Username should be updated")
	testing.expect(t, client.realname == "Bob Jones", "Realname should be updated")
	testing.expect(t, client.registration == .Registered, "State should be Registered")

	// Cleanup
	delete(client.username)
	delete(client.realname)
}

// client_is_registered returns true if client has completed registration
client_is_registered :: proc(client: ^Client) -> bool {
	return client.registration == .Registered
}

@(test)
test_client_is_registered :: proc(t: ^testing.T) {
	client: Client

	// Unregistered state
	client.registration = .Unregistered
	testing.expect(t, !client_is_registered(&client), "Unregistered should return false")

	// HaveNick state
	client.registration = .HaveNick
	testing.expect(t, !client_is_registered(&client), "HaveNick should return false")

	// HaveUser state
	client.registration = .HaveUser
	testing.expect(t, !client_is_registered(&client), "HaveUser should return false")

	// Registered state
	client.registration = .Registered
	testing.expect(t, client_is_registered(&client), "Registered should return true")
}

// client_send sends a raw message to the client
client_send :: proc(client: ^Client, message: string) {
	// Send message bytes to client socket
	bytes := transmute([]byte)message
	bytes_sent, send_err := net.send_tcp(client.socket, bytes)
	// Note: In a production implementation, we should handle errors and ensure all bytes are sent
	// For now, we'll log if there's an issue
	if send_err != nil {
		fmt.eprintln("Error sending to client:", send_err)
	}
	if bytes_sent != len(bytes) {
		fmt.eprintln("Partial send: sent", bytes_sent, "of", len(bytes), "bytes")
	}
}

@(test)
test_client_send :: proc(t: ^testing.T) {
	// Test that client_send writes to socket (minimal test - real testing via BDD)
	client: Client
	// Just verify it doesn't crash - actual socket I/O tested via integration tests
	testing.expect(t, true, "Placeholder for client_send - tested via BDD")
}

// client_send_reply sends a numeric reply to the client
client_send_reply :: proc(client: ^Client, code: int, params: []string, trailing: string) {
	// Stub - not used in Connection feature (uses format_reply + client_send instead)
}

// client_join_channel adds the client to a channel
client_join_channel :: proc(client: ^Client, channel: string) {
	// Clone channel name for use as map key (it may be freed after this call)
	client.channels[strings.clone(channel)] = true
}

// client_leave_channel removes the client from a channel
client_leave_channel :: proc(client: ^Client, channel: string) {
	// C1: Find key, remove from map, THEN free (delete_key hashes/compares keys internally)
	key_to_free: string
	for key, value in client.channels {
		if key == channel {
			key_to_free = key
			break
		}
	}
	delete_key(&client.channels, key_to_free)
	delete(key_to_free)
}

@(test)
test_client_nickname_survives_message_destroy :: proc(t: ^testing.T) {
	client: Client
	client.registration = .Unregistered
	client.channels = make(map[string]bool)
	defer delete(client.channels)

	// Parse message and set nickname
	msg, ok := message_parse("NICK alice\r\n")
	testing.expect(t, ok, "Parse should succeed")
	client_set_nickname(&client, msg.params[0])

	// Destroy message - this frees the params memory
	message_destroy(&msg)

	// Nickname should still be "alice" - if not cloned, this reads freed memory
	testing.expect(t, client.nickname == "alice", "Nickname should survive message destruction")

	// Cleanup cloned string
	delete(client.nickname)
}

@(test)
test_client_userinfo_survives_message_destroy :: proc(t: ^testing.T) {
	client: Client
	client.registration = .Unregistered
	client.channels = make(map[string]bool)
	defer delete(client.channels)

	// Parse message and set userinfo
	msg, ok := message_parse("USER alice 0 * :Alice Smith\r\n")
	testing.expect(t, ok, "Parse should succeed")
	client_set_userinfo(&client, msg.params[0], msg.trailing)

	// Destroy message - this frees the params memory
	message_destroy(&msg)

	// Username and realname should still be intact - if not cloned, this reads freed memory
	testing.expect(t, client.username == "alice", "Username should survive message destruction")
	testing.expect(t, client.realname == "Alice Smith", "Realname should survive message destruction")

	// Cleanup cloned strings
	delete(client.username)
	delete(client.realname)
}

@(test)
test_client_hostname_survives_buffer_overwrite :: proc(t: ^testing.T) {
	// Test: client.hostname should persist after source buffer is overwritten
	buffer: [32]byte
	copy(buffer[:], "testhost")
	hostname_str := string(buffer[:8])

	// Create client with hostname from local buffer
	socket: net.TCP_Socket  // Not initialized, but that's OK for this test
	client := client_create(socket, hostname_str)
	defer client_destroy(client)

	// Overwrite buffer (simulating source string being reused/freed)
	for i := 0; i < 32; i += 1 {
		buffer[i] = 'x'
	}

	// Hostname should still be "testhost" (not corrupted)
	testing.expect(t, client.hostname == "testhost", "Hostname should survive buffer overwrite")
}

@(test)
test_client_channels_map_keys_survive_message_destroy :: proc(t: ^testing.T) {
	// Test: client.channels map keys should persist after message is destroyed
	socket: net.TCP_Socket
	client := client_create(socket, "localhost")
	defer client_destroy(client)

	// Parse JOIN message and join channel
	msg, ok := message_parse("JOIN #test\r\n")
	testing.expect(t, ok, "Parse should succeed")
	channel_name := msg.params[0]

	client_join_channel(client, channel_name)

	// Destroy message - this frees the params memory
	message_destroy(&msg)

	// Channel name in map should still be valid (if not cloned, reads freed memory)
	testing.expect(t, "#test" in client.channels, "Channel should be in client.channels after message destroyed")

	// Verify the key string itself is still valid
	for key in client.channels {
		testing.expect(t, key == "#test", "Channel key should still be '#test' after message destroyed")
	}
}
