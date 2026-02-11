package irc

import "core:testing"

// Nickname validation constants
MAX_NICKNAME_LENGTH :: 16

// validate_nickname checks if a nickname meets IRC requirements (RFC 2812 Section 2.3.1)
// Rules:
// - Not empty
// - Max 16 characters
// - First char: letter (a-zA-Z) or special ([ ] \ ` _ ^ { | })
// - Subsequent chars: letter, digit, special, or hyphen (-)
// Returns true if valid, false otherwise
validate_nickname :: proc(nickname: string) -> bool {
	if len(nickname) == 0 {
		return false
	}

	if len(nickname) > MAX_NICKNAME_LENGTH {
		return false
	}

	// First character must be letter or special
	if !is_letter(nickname[0]) && !is_special(nickname[0]) {
		return false
	}

	// Subsequent characters: letter, digit, special, or hyphen
	for i := 1; i < len(nickname); i += 1 {
		c := nickname[i]
		if !is_letter(c) && !is_digit(c) && !is_special(c) && c != '-' {
			return false
		}
	}

	return true
}

// RFC 2812: letter = %x41-5A / %x61-7A (A-Z / a-z)
is_letter :: proc(c: u8) -> bool {
	return (c >= 'A' && c <= 'Z') || (c >= 'a' && c <= 'z')
}

// RFC 2812: digit = %x30-39 (0-9)
is_digit :: proc(c: u8) -> bool {
	return c >= '0' && c <= '9'
}

// RFC 2812: special = %x5B-60 / %x7B-7D ([ ] \ ` _ ^ { | })
is_special :: proc(c: u8) -> bool {
	return (c >= 0x5B && c <= 0x60) || (c >= 0x7B && c <= 0x7D)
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

	// Contains invalid characters (RFC 2812 violation)
	testing.expect(t, !validate_nickname("nick!name"), "Nickname with ! should be invalid")
	testing.expect(t, !validate_nickname("nick@host"), "Nickname with @ should be invalid")
	testing.expect(t, !validate_nickname("nick#chan"), "Nickname with # should be invalid")
	testing.expect(t, !validate_nickname("nick$money"), "Nickname with $ should be invalid")
	testing.expect(t, !validate_nickname("nick%pct"), "Nickname with % should be invalid")
	testing.expect(t, !validate_nickname("n\x00ck"), "Nickname with NUL should be invalid")
	testing.expect(t, !validate_nickname("nick.name"), "Nickname with . should be invalid")
	testing.expect(t, !validate_nickname("nick*wild"), "Nickname with * should be invalid")

	// Starts with special (RFC 2812 allows [ ] \ ` _ ^ { | } as first char)
	testing.expect(t, !validate_nickname("-hyphen"), "Nickname starting with hyphen should be invalid")

	// Valid nicknames
	testing.expect(t, validate_nickname("alice"), "Simple nickname should be valid")
	testing.expect(t, validate_nickname("a"), "Single char nickname should be valid")
	testing.expect(t, validate_nickname("verylongnicknam1"), "16 char nickname should be valid")
	testing.expect(t, validate_nickname("nick123"), "Nickname with digits (not at start) should be valid")
	testing.expect(t, validate_nickname("nick-name"), "Nickname with hyphen (not first) should be valid")
	testing.expect(t, validate_nickname("[alice]"), "Nickname with brackets should be valid")
	testing.expect(t, validate_nickname("nick_name"), "Nickname with underscore should be valid")
	testing.expect(t, validate_nickname("nick\\slash"), "Nickname with backslash should be valid")
	testing.expect(t, validate_nickname("{nick}"), "Nickname with braces should be valid")
	testing.expect(t, validate_nickname("nick^hat"), "Nickname with caret should be valid")
	testing.expect(t, validate_nickname("nick|pipe"), "Nickname with pipe should be valid")
	testing.expect(t, validate_nickname("`backtick"), "Nickname starting with backtick should be valid")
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
