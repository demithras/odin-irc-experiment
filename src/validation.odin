package irc

import "core:testing"
import "core:strings"

// Nickname validation constants
MAX_NICKNAME_LENGTH :: 16

// validate_nickname checks if a nickname meets IRC requirements
// Rules:
// - Not empty
// - Max 16 characters
// - Cannot start with a digit
// - No spaces
// Returns true if valid, false otherwise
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

@(test)
test_validate_nickname :: proc(t: ^testing.T) {
	// Empty nickname
	testing.expect(t, !validate_nickname(""), "Empty nickname should be invalid")

	// Too long (17 chars)
	testing.expect(t, !validate_nickname("verylongnickname1"), "Nickname > 16 chars should be invalid")

	// Starts with digit
	testing.expect(t, !validate_nickname("123invalid"), "Nickname starting with digit should be invalid")

	// Contains spaces
	testing.expect(t, !validate_nickname("nick with spaces"), "Nickname with spaces should be invalid")

	// Valid nicknames
	testing.expect(t, validate_nickname("alice"), "Simple nickname should be valid")
	testing.expect(t, validate_nickname("a"), "Single char nickname should be valid")
	testing.expect(t, validate_nickname("verylongnicknam1"), "16 char nickname should be valid")
	testing.expect(t, validate_nickname("nick123"), "Nickname with digits (not at start) should be valid")
}

// validate_user_params checks if USER command has enough parameters
// USER command requires: username, mode, unused, realname (4 params)
validate_user_params :: proc(params: []string) -> bool {
	// USER command requires at least 4 parameters
	return len(params) >= 4
}

@(test)
test_validate_user_params :: proc(t: ^testing.T) {
	// Less than 4 params
	testing.expect(t, !validate_user_params([]string{}), "Empty params should be invalid")
	testing.expect(t, !validate_user_params([]string{"frank"}), "1 param should be invalid")
	testing.expect(t, !validate_user_params([]string{"user", "0", "*"}), "3 params should be invalid")

	// Exactly 4 params (valid)
	testing.expect(t, validate_user_params([]string{"alice", "0", "*", "Alice Smith"}), "4 params should be valid")

	// More than 4 params (also valid - trailing gets combined)
	testing.expect(t, validate_user_params([]string{"bob", "0", "*", "Bob", "Jones"}), "5+ params should be valid")
}

// validate_channel_name checks if a channel name meets IRC requirements
// Rules:
// - Must start with '#'
// Returns true if valid, false otherwise
validate_channel_name :: proc(name: string) -> bool {
	// Empty check
	if len(name) == 0 {
		return false
	}

	// Must start with #
	if name[0] != '#' {
		return false
	}

	return true
}

@(test)
test_validate_channel_name :: proc(t: ^testing.T) {
	// Empty channel name
	testing.expect(t, !validate_channel_name(""), "Empty channel name should be invalid")

	// Doesn't start with #
	testing.expect(t, !validate_channel_name("invalid"), "Channel name without # should be invalid")
	testing.expect(t, !validate_channel_name("test"), "Channel name without # should be invalid")

	// Valid channel names
	testing.expect(t, validate_channel_name("#test"), "Channel name starting with # should be valid")
	testing.expect(t, validate_channel_name("#"), "Single # should be valid")
	testing.expect(t, validate_channel_name("#general"), "Standard channel name should be valid")
	testing.expect(t, validate_channel_name("#test-channel"), "Channel with dash should be valid")
}
