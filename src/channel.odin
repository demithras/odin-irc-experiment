package irc

import "core:testing"
import "core:strings"

// Channel represents an IRC channel
Channel :: struct {
	name:     string,
	members:  map[^Client]bool, // Set of clients in the channel
}

// channel_create creates a new channel instance
channel_create :: proc(name: string) -> ^Channel {
	channel := new(Channel)
	channel.name = strings.clone(name)
	channel.members = make(map[^Client]bool)
	return channel
}

// channel_destroy cleans up channel resources
channel_destroy :: proc(channel: ^Channel) {
	delete(channel.name)
	delete(channel.members)
	free(channel)
}

// channel_add_member adds a client to the channel
channel_add_member :: proc(channel: ^Channel, client: ^Client) {
	channel.members[client] = true
}

// channel_remove_member removes a client from the channel
// Returns true if the channel is now empty (should be destroyed)
channel_remove_member :: proc(channel: ^Channel, client: ^Client) -> bool {
	delete_key(&channel.members, client)
	return len(channel.members) == 0
}

// channel_is_member checks if a client is in the channel
channel_is_member :: proc(channel: ^Channel, client: ^Client) -> bool {
	return client in channel.members
}

@(test)
test_channel_create_destroy :: proc(t: ^testing.T) {
	channel := channel_create("#test")
	defer channel_destroy(channel)

	testing.expect(t, channel.name == "#test", "Channel name should be set")
	testing.expect(t, len(channel.members) == 0, "Channel should start with no members")
}

@(test)
test_channel_add_member :: proc(t: ^testing.T) {
	channel := channel_create("#test")
	defer channel_destroy(channel)

	client1: Client
	client1.nickname = "alice"

	channel_add_member(channel, &client1)
	testing.expect(t, len(channel.members) == 1, "Channel should have 1 member")
	testing.expect(t, channel_is_member(channel, &client1), "Client should be in channel")
}

@(test)
test_channel_remove_member :: proc(t: ^testing.T) {
	channel := channel_create("#test")
	defer channel_destroy(channel)

	client1: Client
	client1.nickname = "alice"
	client2: Client
	client2.nickname = "bob"

	// Add two members
	channel_add_member(channel, &client1)
	channel_add_member(channel, &client2)
	testing.expect(t, len(channel.members) == 2, "Channel should have 2 members")

	// Remove first member - channel not empty
	empty1 := channel_remove_member(channel, &client1)
	testing.expect(t, !empty1, "Channel should not be empty after removing 1 of 2")
	testing.expect(t, !channel_is_member(channel, &client1), "Client1 should not be in channel")
	testing.expect(t, channel_is_member(channel, &client2), "Client2 should still be in channel")

	// Remove second member - channel now empty
	empty2 := channel_remove_member(channel, &client2)
	testing.expect(t, empty2, "Channel should be empty after removing last member")
	testing.expect(t, len(channel.members) == 0, "Channel should have 0 members")
}

@(test)
test_channel_is_member :: proc(t: ^testing.T) {
	channel := channel_create("#test")
	defer channel_destroy(channel)

	client1: Client
	client1.nickname = "alice"
	client2: Client
	client2.nickname = "bob"

	// Before adding
	testing.expect(t, !channel_is_member(channel, &client1), "Client should not be member initially")

	// After adding client1
	channel_add_member(channel, &client1)
	testing.expect(t, channel_is_member(channel, &client1), "Client1 should be member")
	testing.expect(t, !channel_is_member(channel, &client2), "Client2 should not be member")

	// After adding client2
	channel_add_member(channel, &client2)
	testing.expect(t, channel_is_member(channel, &client1), "Client1 should still be member")
	testing.expect(t, channel_is_member(channel, &client2), "Client2 should now be member")
}

@(test)
test_channel_name_string_lifetime :: proc(t: ^testing.T) {
	// Test: channel.name should persist after source string is overwritten
	// Create channel from a local buffer
	buffer: [32]byte
	copy(buffer[:], "#test")
	channel_name_str := string(buffer[:5])

	channel := channel_create(channel_name_str)
	defer channel_destroy(channel)

	// Overwrite the buffer (simulating string source being reused/freed)
	for i := 0; i < 32; i += 1 {
		buffer[i] = 'x'
	}

	// channel.name should still be valid (not corrupted)
	testing.expect(t, channel.name == "#test", "Channel name should persist after source buffer overwritten")
}
