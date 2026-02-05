package irc

import "core:fmt"
import "core:net"
import "core:thread"

// Main entry point for the IRC server
main :: proc() {
	server := server_create("0.0.0.0", 6667)
	defer server_destroy(server)

	fmt.println("IRC server starting on port 6667...")
	server_run(server)
}
