package irc

import "core:testing"
import "core:strings"

// Message represents a parsed IRC message
// Format: [":prefix "] command [params] [":" trailing]
Message :: struct {
	prefix:    string,      // Optional prefix (usually server name or nick!user@host)
	command:   string,      // IRC command (e.g., "NICK", "USER", "PRIVMSG")
	params:    [dynamic]string, // Command parameters
	trailing:  string,      // Optional trailing parameter (after ":")
}

// message_parse parses a raw IRC message string into a Message struct
message_parse :: proc(raw: string) -> (Message, bool) {
	msg: Message
	msg.params = make([dynamic]string)

	// Strip CRLF
	line := strings.trim_right(raw, "\r\n")
	if len(line) == 0 {
		return msg, false
	}

	rest := line

	// Parse prefix (if starts with :)
	if strings.has_prefix(rest, ":") {
		parts := strings.split_n(rest[1:], " ", 2)
		if len(parts) < 2 {
			return msg, false
		}
		msg.prefix = parts[0]
		rest = parts[1]
		defer delete(parts)
	}

	// Parse trailing parameter (if contains :)
	if idx := strings.index(rest, " :"); idx != -1 {
		msg.trailing = rest[idx+2:]
		rest = rest[:idx]
	}

	// Split remaining into command and params
	tokens := strings.split(rest, " ")
	defer delete(tokens)

	if len(tokens) == 0 {
		return msg, false
	}

	msg.command = tokens[0]

	// Add remaining tokens as params
	for i := 1; i < len(tokens); i += 1 {
		if len(tokens[i]) > 0 {  // Skip empty tokens
			append(&msg.params, tokens[i])
		}
	}

	return msg, true
}

@(test)
test_message_parse :: proc(t: ^testing.T) {
	// Simple command without prefix
	msg, ok := message_parse("NICK alice\r\n")
	testing.expect(t, ok, "Parse should succeed")
	testing.expect(t, msg.command == "NICK", "Command should be NICK")
	testing.expect(t, len(msg.params) == 1, "Should have 1 param")
	testing.expect(t, msg.params[0] == "alice", "Param should be alice")
	testing.expect(t, msg.prefix == "", "Prefix should be empty")
	testing.expect(t, msg.trailing == "", "Trailing should be empty")

	// Command with trailing parameter
	msg2, ok2 := message_parse("USER alice 0 * :Alice Smith\r\n")
	testing.expect(t, ok2, "Parse should succeed")
	testing.expect(t, msg2.command == "USER", "Command should be USER")
	testing.expect(t, len(msg2.params) == 3, "Should have 3 regular params")
	testing.expect(t, msg2.params[0] == "alice", "First param should be alice")
	testing.expect(t, msg2.params[1] == "0", "Second param should be 0")
	testing.expect(t, msg2.params[2] == "*", "Third param should be *")
	testing.expect(t, msg2.trailing == "Alice Smith", "Trailing should be Alice Smith")

	// Command with prefix (server response)
	msg3, ok3 := message_parse(":server 001 alice :Welcome\r\n")
	testing.expect(t, ok3, "Parse should succeed")
	testing.expect(t, msg3.prefix == "server", "Prefix should be server")
	testing.expect(t, msg3.command == "001", "Command should be 001")
	testing.expect(t, len(msg3.params) == 1, "Should have 1 param")
	testing.expect(t, msg3.params[0] == "alice", "Param should be alice")
	testing.expect(t, msg3.trailing == "Welcome", "Trailing should be Welcome")

	// Empty message should fail
	_, ok4 := message_parse("")
	testing.expect(t, !ok4, "Empty message should fail")

	// Clean up dynamic arrays
	delete(msg.params)
	delete(msg2.params)
	delete(msg3.params)
}

// message_destroy cleans up message resources
message_destroy :: proc(message: ^Message) {
	delete(message.params)
}

// message_format formats a Message back into IRC protocol format
message_format :: proc(message: ^Message) -> string {
	builder := strings.builder_make()
	defer strings.builder_destroy(&builder)

	// Prefix
	if len(message.prefix) > 0 {
		strings.write_string(&builder, ":")
		strings.write_string(&builder, message.prefix)
		strings.write_string(&builder, " ")
	}

	// Command
	strings.write_string(&builder, message.command)

	// Params
	for param in message.params {
		strings.write_string(&builder, " ")
		strings.write_string(&builder, param)
	}

	// Trailing
	if len(message.trailing) > 0 {
		strings.write_string(&builder, " :")
		strings.write_string(&builder, message.trailing)
	}

	strings.write_string(&builder, "\r\n")

	return strings.clone(strings.to_string(builder))
}
