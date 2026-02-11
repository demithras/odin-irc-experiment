"""Mock IRC server for testing."""


class MockIRCServer:
    """Simulates IRC server behavior for unit testing."""

    def __init__(self):
        """Initialize the mock IRC server."""
        self.clients = {}  # client_name -> {nick, user, registered}
        self.registered_nicks = set()  # Track all registered nicknames
        self.channels = {}  # channel_name -> set of client_names

    def register_client(self, client_name):
        """Register a client connection.

        Args:
            client_name: Unique identifier for the client
        """
        self.clients[client_name] = {
            "nick": None,
            "user": None,
            "registered": False
        }

    def process_nick(self, client_name, nickname):
        """Process NICK command for a client.

        Args:
            client_name: Client identifier
            nickname: Requested nickname

        Returns:
            None if successful, or list of error response strings
        """
        # Check for empty nickname
        if nickname == "":
            return [":server 431 * :No nickname given\r\n"]

        # Check for invalid nickname format
        if nickname[0].isdigit() or " " in nickname or len(nickname) > 16:
            return [f":server 432 * {nickname} :Erroneous nickname\r\n"]

        # Check if nickname is already in use
        if nickname in self.registered_nicks:
            return [f":server 433 * {nickname} :Nickname is already in use\r\n"]

        # Store the nickname
        self.clients[client_name]["nick"] = nickname
        self.registered_nicks.add(nickname)

        # Check if registration is complete (NICK + USER both set)
        if self.clients[client_name]["user"] is not None:
            # Registration complete - mark as registered and send welcome
            self.clients[client_name]["registered"] = True
            return self.get_welcome_sequence(nickname)

        return None

    def process_user(self, client_name, username, mode, unused, realname):
        """Process USER command for a client.

        Args:
            client_name: Client identifier
            username: Username
            mode: User mode
            unused: Unused parameter
            realname: Real name

        Returns:
            None if successful, or list of error/response strings
        """
        # Check if client is already registered
        if self.clients[client_name]["registered"]:
            return [f":server 462 {client_name} :You may not reregister\r\n"]

        # Store user information
        self.clients[client_name]["user"] = {
            "username": username,
            "mode": mode,
            "unused": unused,
            "realname": realname
        }

        # Check if registration is complete (NICK + USER both set)
        if self.clients[client_name]["nick"] is not None:
            # Registration complete - mark as registered and send welcome
            self.clients[client_name]["registered"] = True
            nickname = self.clients[client_name]["nick"]
            return self.get_welcome_sequence(nickname)

        return None

    def get_welcome_sequence(self, nickname):
        """Get the 4-message welcome sequence for a newly registered client.

        Args:
            nickname: Client's nickname

        Returns:
            List of 4 welcome message strings
        """
        return [
            f":server 001 {nickname} :Welcome\r\n",
            f":server 002 {nickname} :Your host\r\n",
            f":server 003 {nickname} :Created\r\n",
            f":server 004 {nickname} :Server info\r\n"
        ]

    def validate_channel_name(self, channel):
        """Validate channel name format.

        Args:
            channel: Channel name to validate

        Returns:
            bool: True if valid, False otherwise
        """
        return channel.startswith("#")

    def process_join(self, client_name, channel):
        """Process JOIN command for a client.

        Args:
            client_name: Client identifier
            channel: Channel name to join

        Returns:
            dict with 'joiner_responses' and 'member_responses' keys
            joiner_responses: List of responses for the joining client
            member_responses: Dict of {client_name: [responses]} for other members
        """
        # Validate channel name
        if not self.validate_channel_name(channel):
            nick = self.clients[client_name]["nick"]
            return {
                "joiner_responses": [f":server 403 {nick} {channel} :No such channel\r\n"],
                "member_responses": {}
            }

        nick = self.clients[client_name]["nick"]

        # Create channel if it doesn't exist
        if channel not in self.channels:
            self.channels[channel] = set()

        # Get current members before adding joiner
        current_members = self.channels[channel].copy()

        # Add client to channel
        self.channels[channel].add(client_name)

        # Build joiner responses
        joiner_responses = []

        # JOIN echo
        joiner_responses.append(f":{nick}!{nick}@localhost JOIN {channel}\r\n")

        # RPL_NAMREPLY (353) with all nicks in channel (including joiner)
        all_nicks = " ".join(sorted([self.clients[c]["nick"] for c in self.channels[channel]]))
        joiner_responses.append(f":server 353 {nick} = {channel} :{all_nicks}\r\n")

        # RPL_ENDOFNAMES (366)
        joiner_responses.append(f":server 366 {nick} {channel} :End of /NAMES list\r\n")

        # Notify existing members
        member_responses = {}
        for member_name in current_members:
            member_responses[member_name] = [f":{nick}!{nick}@localhost JOIN {channel}\r\n"]

        return {
            "joiner_responses": joiner_responses,
            "member_responses": member_responses
        }

    def process_part(self, client_name, channel, reason):
        """Process PART command for a client.

        Args:
            client_name: Client identifier
            channel: Channel name to leave
            reason: Optional reason for leaving (can be None)

        Returns:
            dict with 'leaver_responses' and 'member_responses' keys
            leaver_responses: List of responses for the leaving client
            member_responses: Dict of {client_name: [responses]} for remaining members
        """
        nick = self.clients[client_name]["nick"]

        # Check if channel exists
        if channel not in self.channels:
            return {
                "leaver_responses": [f":server 403 {nick} {channel} :No such channel\r\n"],
                "member_responses": {}
            }

        # Check if client is in channel
        if client_name not in self.channels[channel]:
            return {
                "leaver_responses": [f":server 442 {nick} {channel} :You're not on that channel\r\n"],
                "member_responses": {}
            }

        # Build PART message
        if reason:
            part_msg = f":{nick}!{nick}@localhost PART {channel} :{reason}\r\n"
        else:
            part_msg = f":{nick}!{nick}@localhost PART {channel}\r\n"

        # Get remaining members before removing leaver
        remaining_members = self.channels[channel].copy()
        remaining_members.discard(client_name)

        # Remove client from channel
        self.channels[channel].remove(client_name)

        # Clean up empty channels
        if not self.channels[channel]:
            del self.channels[channel]

        # Build responses
        leaver_responses = [part_msg]
        member_responses = {}
        for member_name in remaining_members:
            member_responses[member_name] = [part_msg]

        return {
            "leaver_responses": leaver_responses,
            "member_responses": member_responses
        }

    def process_raw(self, client_name, raw_command):
        """Process raw IRC command.

        Args:
            client_name: Client identifier
            raw_command: Raw command string (without CRLF)

        Returns:
            None if successful, or list of error response strings
        """
        parts = raw_command.split()
        if not parts:
            return None

        command = parts[0].upper()

        # Handle USER command parameter validation
        if command == "USER":
            # USER needs at least 4 parameters: username mode unused :realname
            # But realname starts with : and consumes rest of line
            # So we need at least 4 space-separated tokens total
            if len(parts) < 4:
                return [":server 461 * USER :Not enough parameters\r\n"]

        # Handle PRIVMSG command parameter validation
        if command == "PRIVMSG":
            nick = self.clients[client_name]["nick"]
            # PRIVMSG needs at least recipient
            if len(parts) < 2:
                return [f":server 411 {nick} :No recipient given (PRIVMSG)\r\n"]
            # PRIVMSG needs text (after recipient)
            # Text starts with : and is everything after first :
            if ":" not in raw_command or raw_command.index(":") == len(raw_command) - 1:
                return [f":server 412 {nick} :No text to send\r\n"]

        return None

    def process_ping(self, client_name, token):
        """Process PING command from a client.

        Args:
            client_name: Client identifier
            token: Optional token to echo back

        Returns:
            List of response strings with PONG reply
        """
        if token:
            return [f"PONG localhost :{token}\r\n"]
        else:
            return [f"PONG localhost\r\n"]

    def process_pong(self, client_name, token):
        """Process PONG command from a client.

        Args:
            client_name: Client identifier
            token: Token from client's PONG

        Returns:
            None (no-op in MVP)
        """
        return None

    def process_privmsg(self, sender_name, target, message_text):
        """Process PRIVMSG command from a client.

        Args:
            sender_name: Client identifier sending the message
            target: Channel name or user nickname
            message_text: Message content

        Returns:
            dict with 'sender_responses' and 'member_responses' keys
            sender_responses: None (no echo) or list of error responses
            member_responses: Dict of {client_name: [responses]} for recipients
        """
        sender_nick = self.clients[sender_name]["nick"]

        # Channel message
        if target.startswith("#"):
            # Check if channel exists
            if target not in self.channels:
                return {
                    "sender_responses": [f":server 403 {sender_nick} {target} :No such channel\r\n"],
                    "member_responses": {}
                }

            # Check if sender is in channel
            if sender_name not in self.channels[target]:
                return {
                    "sender_responses": [f":server 404 {sender_nick} {target} :Cannot send to channel\r\n"],
                    "member_responses": {}
                }

            # Broadcast to all members except sender
            member_responses = {}
            message = f":{sender_nick}!{sender_nick}@localhost PRIVMSG {target} :{message_text}\r\n"
            for member_name in self.channels[target]:
                if member_name != sender_name:
                    member_responses[member_name] = [message]

            return {
                "sender_responses": None,
                "member_responses": member_responses
            }

        # Direct message to user
        # Find client by nickname
        target_client = None
        for client_name, client_info in self.clients.items():
            if client_info["nick"] == target:
                target_client = client_name
                break

        # Check if target exists
        if not target_client:
            return {
                "sender_responses": [f":server 401 {sender_nick} {target} :No such nick/channel\r\n"],
                "member_responses": {}
            }

        # Deliver message
        message = f":{sender_nick}!{sender_nick}@localhost PRIVMSG {target} :{message_text}\r\n"
        member_responses = {target_client: [message]}

        return {
            "sender_responses": None,
            "member_responses": member_responses
        }

    def process_quit(self, client_name, reason=None):
        """Process QUIT command for a client.

        Args:
            client_name: Client identifier
            reason: Optional quit reason

        Returns:
            dict with 'quitter_responses', 'member_responses', and 'connection_closed' keys
            quitter_responses: ERROR message for the quitting client
            member_responses: Dict of {client_name: [responses]} for other users
            connection_closed: bool indicating connection should be closed
        """
        # Use default reason if not provided
        quit_reason = reason if reason else "Client Quit"

        # Build ERROR message for quitter
        error_msg = f"ERROR :Closing Link: localhost ({quit_reason})\r\n"

        # Check if client is registered
        client_info = self.clients.get(client_name)
        if not client_info or not client_info["registered"]:
            # Unregistered client — just send ERROR, no broadcast
            # Mark connection as closed
            if client_info:
                self.clients[client_name]["connection_closed"] = True
            return {
                "quitter_responses": [error_msg],
                "member_responses": {},
                "connection_closed": True
            }

        nick = client_info["nick"]

        # Build QUIT broadcast for peers
        quit_msg = f":{nick}!{nick}@localhost QUIT :{quit_reason}\r\n"

        # Collect all peers who should receive QUIT (users in same channels)
        peers = set()
        for channel_name, members in self.channels.items():
            if client_name in members:
                # Add all members of this channel except quitter
                peers.update(members - {client_name})

        # Build member responses
        member_responses = {}
        for peer_name in peers:
            member_responses[peer_name] = [quit_msg]

        # Remove client from all channels
        for channel_name in list(self.channels.keys()):
            if client_name in self.channels[channel_name]:
                self.channels[channel_name].remove(client_name)
                # Remove empty channels
                if not self.channels[channel_name]:
                    del self.channels[channel_name]

        # Mark connection as closed (but don't delete client yet)
        self.clients[client_name]["connection_closed"] = True

        return {
            "quitter_responses": [error_msg],
            "member_responses": member_responses,
            "connection_closed": True
        }

    def simulate_connection_drop(self, client_name):
        """Simulate abnormal disconnection for a client.

        Args:
            client_name: Client identifier

        Returns:
            dict with 'quitter_responses', 'member_responses', and 'connection_closed' keys
            quitter_responses: None (client is gone)
            member_responses: Dict of {client_name: [responses]} for other users
            connection_closed: bool indicating connection should be closed
        """
        # Use default reason for connection drop
        reason = "Connection closed"

        # Process as QUIT but without sending ERROR to the dropped client
        result = self.process_quit(client_name, reason)

        # Override quitter_responses to None (client is gone)
        return {
            "quitter_responses": None,
            "member_responses": result["member_responses"],
            "connection_closed": True
        }
