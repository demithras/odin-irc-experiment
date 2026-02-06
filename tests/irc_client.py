"""IRC Client test helper for BDD scenarios."""
import socket


class IRCClient:
    """Helper class representing an IRC client for testing."""

    def __init__(self, name):
        """Initialize the client with a name.

        Args:
            name: Client identifier used in BDD scenarios
        """
        self.name = name
        self.socket = None
        self.socket_file = None
        self.messages = []

    def connect(self, host, port):
        """Connect to IRC server.

        Args:
            host: Server hostname or IP
            port: Server port number
        """
        self.socket = socket.create_connection((host, port))
        # Create a file object for reading that stays open
        self.socket_file = self.socket.makefile('r', encoding='utf-8')

    def send_nick(self, nickname):
        """Send NICK command to server.

        Args:
            nickname: Desired nickname
        """
        self.socket.sendall(f"NICK {nickname}\r\n".encode('utf-8'))

    def send_user(self, username, mode, unused, realname):
        """Send USER command to server.

        Args:
            username: Username
            mode: User mode (typically "0")
            unused: Unused parameter (typically "*")
            realname: Real name (human-readable)
        """
        self.socket.sendall(f"USER {username} {mode} {unused} :{realname}\r\n".encode('utf-8'))

    def send_raw(self, command):
        """Send raw IRC command to server.

        Args:
            command: Raw IRC command (without CRLF)
        """
        self.socket.sendall(f"{command}\r\n".encode('utf-8'))

    def receive_message(self):
        """Receive one line from server.

        Returns:
            str: Received message without CRLF
        """
        if self.socket_file is None:
            # Fallback for mock/legacy usage
            with self.socket.makefile('r', encoding='utf-8') as f:
                line = f.readline()
                message = line.rstrip('\r\n')
                self.messages.append(message)
                return message
        else:
            # Use persistent file object
            line = self.socket_file.readline()
            message = line.rstrip('\r\n')
            self.messages.append(message)
            return message

    def has_reply_code(self, code):
        """Check if a specific reply code exists in received messages.

        Args:
            code: Numeric reply code as string (e.g., "001", "433")

        Returns:
            bool: True if code found in any received message
        """
        for message in self.messages:
            parts = message.split()
            if len(parts) >= 2 and parts[1] == code:
                return True
        return False

    def feed_responses(self, responses):
        """Feed mock responses into the message buffer.

        Args:
            responses: List of response strings (with CRLF)
        """
        for response in responses:
            # Strip CRLF and add to messages
            message = response.rstrip('\r\n')
            self.messages.append(message)
