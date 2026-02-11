"""ServerBackend abstraction for unified IRC server testing."""
import select
import time


class ServerBackend:
    """Abstract interface for IRC server interaction in tests."""

    def setup_client(self, client_name):
        """Set up a client connection.

        Args:
            client_name: Unique identifier for the client

        Returns:
            IRCClient instance
        """
        raise NotImplementedError

    def setup_registered_client(self, client_name):
        """Set up a client that is fully registered.

        Args:
            client_name: Unique identifier for the client

        Returns:
            IRCClient instance
        """
        raise NotImplementedError

    def send_nick(self, client_name, nickname):
        """Send NICK command for a client.

        Args:
            client_name: Client identifier
            nickname: Desired nickname

        Returns:
            List of response strings (empty if no error)
        """
        raise NotImplementedError

    def send_user(self, client_name, username, mode, unused, realname):
        """Send USER command for a client.

        Args:
            client_name: Client identifier
            username: Username
            mode: User mode
            unused: Unused parameter
            realname: Real name

        Returns:
            List of response strings (empty if no error)
        """
        raise NotImplementedError

    def send_raw(self, client_name, raw_command):
        """Send raw IRC command for a client.

        Args:
            client_name: Client identifier
            raw_command: Raw command string (without CRLF)

        Returns:
            List of response strings (empty if no error)
        """
        raise NotImplementedError

    def send_join(self, client_name, channel):
        """Send JOIN command for a client.

        Args:
            client_name: Client identifier
            channel: Channel name to join

        Returns:
            List of response strings (empty if no error)
        """
        raise NotImplementedError

    def send_part(self, client_name, channel, reason=None):
        """Send PART command for a client.

        Args:
            client_name: Client identifier
            channel: Channel name to leave
            reason: Optional reason for leaving

        Returns:
            List of response strings (empty if no error)
        """
        raise NotImplementedError

    def get_client_channels(self, client_name):
        """Get list of channels a client is in.

        Args:
            client_name: Client identifier

        Returns:
            List of channel names
        """
        raise NotImplementedError

    def send_privmsg(self, sender_name, target, message_text):
        """Send PRIVMSG command for a client.

        Args:
            sender_name: Client identifier sending the message
            target: Channel name or user nickname
            message_text: Message content

        Returns:
            List of response strings (empty if successful, error if failed)
        """
        raise NotImplementedError

    def send_ping(self, client_name, token):
        """Send PING command for a client.

        Args:
            client_name: Client identifier
            token: Token to echo back (can be empty string)

        Returns:
            List of response strings with PONG reply
        """
        raise NotImplementedError

    def send_pong(self, client_name, token):
        """Send PONG command for a client.

        Args:
            client_name: Client identifier
            token: Token from PONG command

        Returns:
            List of response strings (empty for no-op)
        """
        raise NotImplementedError

    def send_quit(self, client_name, reason=None):
        """Send QUIT command for a client.

        Args:
            client_name: Client identifier
            reason: Optional quit reason

        Returns:
            List of response strings (ERROR message)
        """
        raise NotImplementedError

    def simulate_disconnect(self, client_name):
        """Simulate abnormal disconnection for a client.

        Args:
            client_name: Client identifier

        Returns:
            None (no response to dropped client)
        """
        raise NotImplementedError

    def is_connection_closed(self, client_name):
        """Check if connection is closed for a client.

        Args:
            client_name: Client identifier

        Returns:
            bool: True if connection is closed
        """
        raise NotImplementedError

    def channel_exists(self, channel_name):
        """Check if a channel exists.

        Args:
            channel_name: Channel name

        Returns:
            bool: True if channel exists
        """
        raise NotImplementedError


class MockBackend(ServerBackend):
    """Uses MockIRCServer — fast, no network."""

    def __init__(self):
        """Initialize the mock backend."""
        from tests.mock_irc_server import MockIRCServer
        self.mock_server = MockIRCServer()
        self.clients = {}  # client_name -> IRCClient

    def setup_client(self, client_name):
        """Set up a client connection.

        Args:
            client_name: Unique identifier for the client

        Returns:
            IRCClient instance
        """
        from tests.irc_client import IRCClient
        client = IRCClient(client_name)
        self.mock_server.register_client(client_name)
        self.clients[client_name] = client
        return client

    def setup_registered_client(self, client_name):
        """Set up a client that is fully registered.

        Args:
            client_name: Unique identifier for the client

        Returns:
            IRCClient instance
        """
        from tests.irc_client import IRCClient
        client = IRCClient(client_name)
        self.mock_server.register_client(client_name)
        self.clients[client_name] = client

        # Register with NICK and USER
        self.mock_server.process_nick(client_name, client_name)
        responses = self.mock_server.process_user(client_name, client_name, "0", "*", f"{client_name} User")

        # Feed welcome responses to client
        if responses:
            client.feed_responses(responses)

        return client

    def send_nick(self, client_name, nickname):
        """Send NICK command for a client.

        Args:
            client_name: Client identifier
            nickname: Desired nickname

        Returns:
            List of response strings (empty if no error)
        """
        responses = self.mock_server.process_nick(client_name, nickname)
        return responses if responses else []

    def send_user(self, client_name, username, mode, unused, realname):
        """Send USER command for a client.

        Args:
            client_name: Client identifier
            username: Username
            mode: User mode
            unused: Unused parameter
            realname: Real name

        Returns:
            List of response strings (empty if no error)
        """
        responses = self.mock_server.process_user(client_name, username, mode, unused, realname)
        return responses if responses else []

    def send_raw(self, client_name, raw_command):
        """Send raw IRC command for a client.

        Args:
            client_name: Client identifier
            raw_command: Raw command string (without CRLF)

        Returns:
            List of response strings (empty if no error)
        """
        responses = self.mock_server.process_raw(client_name, raw_command)
        return responses if responses else []

    def send_join(self, client_name, channel):
        """Send JOIN command for a client.

        Args:
            client_name: Client identifier
            channel: Channel name to join

        Returns:
            List of response strings (empty if no error)
        """
        result = self.mock_server.process_join(client_name, channel)

        # Feed joiner's responses to joiner's client
        client = self.clients[client_name]
        if result["joiner_responses"]:
            client.feed_responses(result["joiner_responses"])

        # Feed notification responses to other clients
        for member_name, responses in result["member_responses"].items():
            if member_name in self.clients:
                self.clients[member_name].feed_responses(responses)

        return result["joiner_responses"]

    def send_part(self, client_name, channel, reason=None):
        """Send PART command for a client.

        Args:
            client_name: Client identifier
            channel: Channel name to leave
            reason: Optional reason for leaving

        Returns:
            List of response strings (empty if no error)
        """
        result = self.mock_server.process_part(client_name, channel, reason)

        # Feed leaver's responses to leaver's client
        client = self.clients[client_name]
        if result["leaver_responses"]:
            client.feed_responses(result["leaver_responses"])

        # Feed notification responses to remaining members
        for member_name, responses in result["member_responses"].items():
            if member_name in self.clients:
                self.clients[member_name].feed_responses(responses)

        return result["leaver_responses"]

    def get_client_channels(self, client_name):
        """Get list of channels a client is in.

        Args:
            client_name: Client identifier

        Returns:
            List of channel names
        """
        channels = []
        for channel_name, members in self.mock_server.channels.items():
            if client_name in members:
                channels.append(channel_name)
        return channels

    def send_privmsg(self, sender_name, target, message_text):
        """Send PRIVMSG command for a client.

        Args:
            sender_name: Client identifier sending the message
            target: Channel name or user nickname
            message_text: Message content

        Returns:
            List of response strings (empty if successful, error if failed)
        """
        result = self.mock_server.process_privmsg(sender_name, target, message_text)

        # Feed sender's error responses if any
        if result["sender_responses"]:
            sender_client = self.clients[sender_name]
            sender_client.feed_responses(result["sender_responses"])

        # Feed member responses to recipients
        for member_name, responses in result["member_responses"].items():
            if member_name in self.clients:
                self.clients[member_name].feed_responses(responses)

        # Return error responses if any (empty list if successful)
        return result["sender_responses"] if result["sender_responses"] else []

    def send_ping(self, client_name, token):
        """Send PING command for a client.

        Args:
            client_name: Client identifier
            token: Token to echo back (can be empty string)

        Returns:
            List of response strings with PONG reply
        """
        responses = self.mock_server.process_ping(client_name, token)
        # Feed PONG response to client
        if responses:
            client = self.clients[client_name]
            client.feed_responses(responses)
        return responses

    def send_pong(self, client_name, token):
        """Send PONG command for a client.

        Args:
            client_name: Client identifier
            token: Token from PONG command

        Returns:
            List of response strings (empty for no-op)
        """
        responses = self.mock_server.process_pong(client_name, token)
        return responses if responses else []

    def send_quit(self, client_name, reason=None):
        """Send QUIT command for a client.

        Args:
            client_name: Client identifier
            reason: Optional quit reason

        Returns:
            List of response strings (ERROR message)
        """
        result = self.mock_server.process_quit(client_name, reason)

        # Feed quitter's ERROR response
        if result["quitter_responses"]:
            quitter_client = self.clients[client_name]
            quitter_client.feed_responses(result["quitter_responses"])

        # Feed QUIT broadcast to peers
        for member_name, responses in result["member_responses"].items():
            if member_name in self.clients:
                self.clients[member_name].feed_responses(responses)

        return result["quitter_responses"] if result["quitter_responses"] else []

    def simulate_disconnect(self, client_name):
        """Simulate abnormal disconnection for a client.

        Args:
            client_name: Client identifier

        Returns:
            None (no response to dropped client)
        """
        result = self.mock_server.simulate_connection_drop(client_name)

        # Feed QUIT broadcast to peers (no response to dropped client)
        for member_name, responses in result["member_responses"].items():
            if member_name in self.clients:
                self.clients[member_name].feed_responses(responses)

        return None

    def is_connection_closed(self, client_name):
        """Check if connection is closed for a client.

        Args:
            client_name: Client identifier

        Returns:
            bool: True if connection is closed
        """
        return self.mock_server.clients[client_name].get("connection_closed", False)

    def channel_exists(self, channel_name):
        """Check if a channel exists.

        Args:
            channel_name: Channel name

        Returns:
            bool: True if channel exists
        """
        return channel_name in self.mock_server.channels


class RealBackend(ServerBackend):
    """Uses real TCP to Odin binary."""

    def __init__(self, host="localhost", port=6667):
        """Initialize the real backend.

        Args:
            host: IRC server hostname
            port: IRC server port
        """
        self.host = host
        self.port = port
        self.clients = {}  # client_name -> IRCClient
        self._client_channels = {}  # client_name -> set of channels

    def setup_client(self, client_name):
        """Set up a client connection.

        Args:
            client_name: Unique identifier for the client

        Returns:
            IRCClient instance
        """
        from tests.irc_client import IRCClient
        client = IRCClient(client_name)
        client.connect(self.host, self.port)
        self.clients[client_name] = client
        time.sleep(0.05)  # Small delay for connection to stabilize
        return client

    def setup_registered_client(self, client_name):
        """Set up a client that is fully registered.

        Args:
            client_name: Unique identifier for the client

        Returns:
            IRCClient instance
        """
        from tests.irc_client import IRCClient
        client = IRCClient(client_name)
        client.connect(self.host, self.port)
        self.clients[client_name] = client

        # Register the client with NICK and USER
        client.send_nick(client_name)
        client.send_user(client_name, "0", "*", f"{client_name.capitalize()} User")

        # Read registration replies (001, 002, 003, 004)
        responses = self._read_responses(client, max_messages=4)
        for msg in responses:
            client.messages.append(msg)

        time.sleep(0.05)  # Small delay for registration to complete
        return client

    def _read_responses(self, client, max_messages=4, timeout=1.0, stop_codes=None):
        """Read responses using select() + raw recv() to avoid makefile buffering issues.

        Uses socket.recv() directly instead of makefile().readline() because
        makefile's internal buffer and select() are unaware of each other —
        readline() consumes all socket data into Python's buffer, making
        select() report "not ready" even when lines remain unread.

        Args:
            client: IRCClient instance
            max_messages: Maximum number of messages to read
            timeout: Seconds to wait for each message
            stop_codes: List of IRC codes that stop reading early

        Returns:
            List of response strings
        """
        responses = []
        buf = b""
        for _ in range(max_messages):
            while b"\r\n" not in buf:
                ready, _, _ = select.select([client.socket], [], [], timeout)
                if not ready:
                    return responses
                chunk = client.socket.recv(4096)
                if not chunk:
                    return responses
                buf += chunk
            line, buf = buf.split(b"\r\n", 1)
            msg = line.decode("utf-8")
            responses.append(msg)
            if stop_codes and any(code in msg for code in stop_codes):
                break
        return responses

    def send_nick(self, client_name, nickname):
        """Send NICK command for a client.

        Args:
            client_name: Client identifier
            nickname: Desired nickname

        Returns:
            List of response strings (empty if no error)
        """
        client = self.clients[client_name]
        client.send_nick(nickname)
        time.sleep(0.05)  # Allow server to process
        return self._read_responses(client, stop_codes=["431", "432", "433"])

    def send_user(self, client_name, username, mode, unused, realname):
        """Send USER command for a client.

        Args:
            client_name: Client identifier
            username: Username
            mode: User mode
            unused: Unused parameter
            realname: Real name

        Returns:
            List of response strings (empty if no error)
        """
        client = self.clients[client_name]
        client.send_user(username, mode, unused, realname)
        time.sleep(0.05)  # Allow server to process
        return self._read_responses(client, stop_codes=["461", "462"])

    def send_raw(self, client_name, raw_command):
        """Send raw IRC command for a client.

        Args:
            client_name: Client identifier
            raw_command: Raw command string (without CRLF)

        Returns:
            List of response strings (empty if no error)
        """
        client = self.clients[client_name]
        client.send_raw(raw_command)
        time.sleep(0.05)  # Allow server to process
        return self._read_responses(client, max_messages=1)

    def send_join(self, client_name, channel):
        """Send JOIN command for a client.

        Args:
            client_name: Client identifier
            channel: Channel name to join

        Returns:
            List of response strings (empty if no error)
        """
        client = self.clients[client_name]
        client.send_raw(f"JOIN {channel}")
        time.sleep(0.1)  # Allow server to process

        # Read responses: JOIN echo + RPL_NAMREPLY (353) + RPL_ENDOFNAMES (366)
        # OR just ERR_NOSUCHCHANNEL (403)
        responses = self._read_responses(client, max_messages=3, stop_codes=["366", "403"])
        for msg in responses:
            client.messages.append(msg)

        # Track channel membership locally
        if not any("403" in msg for msg in responses):  # No error
            if client_name not in self._client_channels:
                self._client_channels[client_name] = set()
            self._client_channels[client_name].add(channel)

        # CRITICAL: If other clients are in the channel, they also receive a JOIN echo
        # We need to read those messages too. For each OTHER registered client that
        # might be in the channel, try reading with a short timeout.
        for other_name, other_client in self.clients.items():
            if other_name != client_name:
                other_responses = self._read_responses(other_client, max_messages=1, timeout=0.2)
                for msg in other_responses:
                    other_client.messages.append(msg)

        return responses

    def send_part(self, client_name, channel, reason=None):
        """Send PART command for a client.

        Args:
            client_name: Client identifier
            channel: Channel name to leave
            reason: Optional reason for leaving

        Returns:
            List of response strings (empty if no error)
        """
        client = self.clients[client_name]
        if reason:
            client.send_raw(f"PART {channel} :{reason}")
        else:
            client.send_raw(f"PART {channel}")
        time.sleep(0.1)

        # Read PART echo or error
        responses = self._read_responses(client, max_messages=1, stop_codes=["403", "442"])
        for msg in responses:
            client.messages.append(msg)

        # Track channel membership locally
        if not any("442" in msg or "403" in msg for msg in responses):  # No error
            if client_name in self._client_channels:
                self._client_channels[client_name].discard(channel)

        # Read PART notification for other clients
        for other_name, other_client in self.clients.items():
            if other_name != client_name:
                other_responses = self._read_responses(other_client, max_messages=1, timeout=0.2)
                for msg in other_responses:
                    other_client.messages.append(msg)

        return responses

    def get_client_channels(self, client_name):
        """Get list of channels a client is in.

        Args:
            client_name: Client identifier

        Returns:
            List of channel names
        """
        return list(self._client_channels.get(client_name, set()))

    def send_privmsg(self, sender_name, target, message_text):
        """Send PRIVMSG command for a client.

        Args:
            sender_name: Client identifier sending the message
            target: Channel name or user nickname
            message_text: Message content

        Returns:
            List of response strings (empty if successful, error if failed)
        """
        sender_client = self.clients[sender_name]
        sender_client.send_raw(f"PRIVMSG {target} :{message_text}")
        time.sleep(0.15)  # Allow server to process and broadcast

        # Read sender's response (empty if successful, error otherwise)
        sender_responses = self._read_responses(sender_client, max_messages=1, timeout=0.3, stop_codes=["401", "403", "404", "411", "412"])
        for msg in sender_responses:
            sender_client.messages.append(msg)

        # If no error, poll ALL other clients for PRIVMSG delivery
        # (multi-client pattern from send_join/send_part)
        if not sender_responses:  # Empty = success
            for other_name, other_client in self.clients.items():
                if other_name != sender_name:
                    other_responses = self._read_responses(other_client, max_messages=1, timeout=0.3)
                    for msg in other_responses:
                        other_client.messages.append(msg)

        return sender_responses

    def send_ping(self, client_name, token):
        """Send PING command for a client.

        Args:
            client_name: Client identifier
            token: Token to echo back (can be empty string)

        Returns:
            List of response strings with PONG reply
        """
        client = self.clients[client_name]
        if token:
            client.send_raw(f"PING {token}")
        else:
            client.send_raw("PING")
        time.sleep(0.05)

        # Read PONG response
        responses = self._read_responses(client, max_messages=1, timeout=0.3)
        for msg in responses:
            client.messages.append(msg)

        return responses

    def send_pong(self, client_name, token):
        """Send PONG command for a client.

        Args:
            client_name: Client identifier
            token: Token from PONG command

        Returns:
            List of response strings (empty for no-op)
        """
        client = self.clients[client_name]
        if token:
            client.send_raw(f"PONG {token}")
        else:
            client.send_raw("PONG")
        time.sleep(0.05)

        # No response expected (no-op)
        return []

    def send_quit(self, client_name, reason=None):
        """Send QUIT command for a client.

        Args:
            client_name: Client identifier
            reason: Optional quit reason

        Returns:
            List of response strings (ERROR message)
        """
        client = self.clients[client_name]
        if reason:
            client.send_raw(f"QUIT :{reason}")
        else:
            client.send_raw("QUIT")
        time.sleep(0.15)

        # Read ERROR response for quitter
        responses = self._read_responses(client, max_messages=1, timeout=0.3)
        for msg in responses:
            client.messages.append(msg)

        # Read QUIT broadcasts for other clients
        for other_name, other_client in self.clients.items():
            if other_name != client_name:
                other_responses = self._read_responses(other_client, max_messages=1, timeout=0.3)
                for msg in other_responses:
                    other_client.messages.append(msg)

        # Remove client from local channel tracking
        if client_name in self._client_channels:
            channels_to_check = list(self._client_channels[client_name])
            del self._client_channels[client_name]

            # Check if any channels are now empty
            for channel in channels_to_check:
                has_members = any(
                    channel in client_set
                    for client_set in self._client_channels.values()
                )
                # Note: We can't actually delete the channel on the server
                # This is just local tracking

        return responses

    def simulate_disconnect(self, client_name):
        """Simulate abnormal disconnection for a client.

        Args:
            client_name: Client identifier

        Returns:
            None (no response to dropped client)
        """
        # Close the socket without sending QUIT
        client = self.clients[client_name]
        if client.socket:
            # Use shutdown() to send FIN packet before close()
            # This ensures the server's recv() returns immediately
            import socket
            try:
                client.socket.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass  # Socket might already be closed
            client.socket.close()
            client.socket = None

        # The server should detect the dropped connection immediately when recv_tcp() returns 0.
        # However, we need to poll other clients for the QUIT broadcast with retries
        # because the broadcast might not arrive instantly.
        max_attempts = 5
        for attempt in range(max_attempts):
            time.sleep(0.5)  # Wait between polls
            for other_name, other_client in self.clients.items():
                if other_name != client_name:
                    other_responses = self._read_responses(other_client, max_messages=1, timeout=0.5)
                    for msg in other_responses:
                        other_client.messages.append(msg)

        # Remove client from local channel tracking
        if client_name in self._client_channels:
            del self._client_channels[client_name]

        return None

    def is_connection_closed(self, client_name):
        """Check if connection is closed for a client.

        Args:
            client_name: Client identifier

        Returns:
            bool: True if connection is closed
        """
        client = self.clients[client_name]
        if client.socket is None:
            return True

        # Check if socket file descriptor is invalid
        try:
            fd = client.socket.fileno()
            if fd == -1:
                return True
        except OSError:
            return True

        # Attempt a non-blocking peek to detect server-side closure
        import socket
        client.socket.setblocking(False)
        try:
            data = client.socket.recv(1, socket.MSG_PEEK)
            if len(data) == 0:
                # Server closed connection (EOF)
                return True
        except BlockingIOError:
            # No data available, connection still open
            return False
        except OSError:
            # Connection error, socket is closed
            return True
        finally:
            # Restore blocking mode
            try:
                client.socket.setblocking(True)
            except OSError:
                pass

        return False

    def channel_exists(self, channel_name):
        """Check if a channel exists.

        Args:
            channel_name: Channel name

        Returns:
            bool: True if channel exists
        """
        # For RealBackend, we can't directly query server state
        # We track locally based on JOIN/PART/QUIT events
        return any(
            channel_name in client_channels
            for client_channels in self._client_channels.values()
        )
