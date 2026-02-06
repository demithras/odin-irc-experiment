"""Mock IRC server for testing."""


class MockIRCServer:
    """Simulates IRC server behavior for unit testing."""

    def __init__(self):
        """Initialize the mock IRC server."""
        self.clients = {}  # client_name -> {nick, user, registered}
        self.registered_nicks = set()  # Track all registered nicknames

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

        return None
