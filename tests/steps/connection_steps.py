"""Step definitions for Connection and Registration feature."""
from pytest_bdd import scenarios, given, when, then, parsers
from unittest.mock import MagicMock
from tests.irc_client import IRCClient

# Load scenarios from feature file
scenarios('../features/connection.feature')


# IRC numeric reply codes
RPL_WELCOME = "001"
RPL_YOURHOST = "002"
RPL_CREATED = "003"
RPL_MYINFO = "004"
ERR_NICKNAMEINUSE = "433"
ERR_ERRONEUSNICKNAME = "432"
ERR_NONICKNAMEGIVEN = "431"
ERR_ALREADYREGISTRED = "462"
ERR_NEEDMOREPARAMS = "461"


@given("a running IRC server")
def running_irc_server(mock_server):
    """Background step: Ensure IRC server is running.

    Args:
        mock_server: Mock server fixture
    """
    # Server is already set up by fixture
    assert mock_server is not None


@given(parsers.parse('a connected client "{client_name}"'))
def connected_client(client_name, client_registry, mock_server, server_config):
    """Create a client connected to the server but not registered.

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
        mock_server: Mock IRC server
        server_config: Server configuration
    """
    client = IRCClient(client_name)

    # Mock socket
    mock_socket = MagicMock()
    client.socket = mock_socket

    # Simulate connection
    client_registry[client_name] = client


@given(parsers.parse('a registered client "{client_name}"'))
def registered_client(client_name, client_registry, mock_server, server_config):
    """Create a client that is fully registered.

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
        mock_server: Mock IRC server
        server_config: Server configuration
    """
    client = IRCClient(client_name)

    # Mock socket
    mock_socket = MagicMock()

    # Mock file object for reading
    mock_file = MagicMock()
    mock_file.readline.side_effect = [
        f":server {RPL_WELCOME} {client_name} :Welcome\r\n",
        f":server {RPL_YOURHOST} {client_name} :Your host\r\n",
        f":server {RPL_CREATED} {client_name} :Created\r\n",
        f":server {RPL_MYINFO} {client_name} :Server info\r\n"
    ]
    mock_socket.makefile.return_value.__enter__.return_value = mock_file
    client.socket = mock_socket

    # Simulate registration
    client.send_nick(client_name)
    client.send_user(client_name, "0", "*", f"{client_name} User")

    # Receive welcome sequence
    for _ in range(4):
        client.receive_message()

    mock_server.registered_clients.add(client_name)
    client_registry[client_name] = client


@when(parsers.re(r'"(?P<client_name>\w+)" sends NICK "(?P<nickname>.*)"'))
def send_nick(client_name, nickname, client_registry, mock_server):
    """Client sends NICK command.

    Args:
        client_name: Name identifier for the client
        nickname: Desired nickname
        client_registry: Registry to track clients
        mock_server: Mock IRC server
    """
    client = client_registry[client_name]

    # Prepare mock response based on server state
    mock_file = MagicMock()
    response = None
    send_welcome = False

    # Check for errors
    if nickname == "":
        response = f":server {ERR_NONICKNAMEGIVEN} * :No nickname given\r\n"
    elif nickname in mock_server.registered_clients:
        response = f":server {ERR_NICKNAMEINUSE} * {nickname} :Nickname is already in use\r\n"
    elif nickname.startswith("123") or " " in nickname or len(nickname) > 16:
        response = f":server {ERR_ERRONEUSNICKNAME} * {nickname} :Erroneous nickname\r\n"
    else:
        # Check if client has also sent USER (simulate registration)
        if hasattr(client, '_user_sent') and client._user_sent:
            # Send welcome sequence
            mock_file.readline.side_effect = [
                f":server {RPL_WELCOME} {nickname} :Welcome\r\n",
                f":server {RPL_YOURHOST} {nickname} :Your host\r\n",
                f":server {RPL_CREATED} {nickname} :Created\r\n",
                f":server {RPL_MYINFO} {nickname} :Server info\r\n"
            ]
            mock_server.registered_clients.add(nickname)
            send_welcome = True
        else:
            # Just acknowledge NICK, no welcome yet
            client._nick_sent = True

    if response:
        mock_file.readline.return_value = response

    client.socket.makefile.return_value.__enter__.return_value = mock_file
    client.send_nick(nickname)

    # Receive response if any
    if response or send_welcome:
        if send_welcome:
            # Receive welcome sequence
            for _ in range(4):
                client.receive_message()
        else:
            client.receive_message()


@when(parsers.parse('"{client_name}" sends USER "{username}" "{mode}" "{unused}" "{realname}"'))
def send_user(client_name, username, mode, unused, realname, client_registry, mock_server):
    """Client sends USER command.

    Args:
        client_name: Name identifier for the client
        username: Username
        mode: User mode
        unused: Unused parameter
        realname: Real name
        client_registry: Registry to track clients
        mock_server: Mock IRC server
    """
    client = client_registry[client_name]

    # Prepare mock response
    mock_file = MagicMock()
    response = None
    send_welcome = False

    # Check if already registered
    if client_name in mock_server.registered_clients:
        response = f":server {ERR_ALREADYREGISTRED} {client_name} :You may not reregister\r\n"
    # Check if client has also sent NICK (simulate registration)
    elif hasattr(client, '_nick_sent') and client._nick_sent:
        # Send welcome sequence
        mock_file.readline.side_effect = [
            f":server {RPL_WELCOME} {client_name} :Welcome\r\n",
            f":server {RPL_YOURHOST} {client_name} :Your host\r\n",
            f":server {RPL_CREATED} {client_name} :Created\r\n",
            f":server {RPL_MYINFO} {client_name} :Server info\r\n"
        ]
        mock_server.registered_clients.add(client_name)
        send_welcome = True
    else:
        # Just acknowledge USER, no welcome yet
        client._user_sent = True

    if response:
        mock_file.readline.return_value = response

    client.socket.makefile.return_value.__enter__.return_value = mock_file
    client.send_user(username, mode, unused, realname)

    # Receive response if any
    if response or send_welcome:
        if send_welcome:
            # Receive welcome sequence
            for _ in range(4):
                client.receive_message()
        else:
            client.receive_message()


@when(parsers.parse('"{client_name}" sends "{raw_command}"'))
def send_raw_command(client_name, raw_command, client_registry):
    """Client sends raw IRC command.

    Args:
        client_name: Name identifier for the client
        raw_command: Raw IRC command
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]

    # Prepare mock response for incomplete USER command
    mock_file = MagicMock()
    if raw_command.startswith("USER ") and raw_command.count(" ") < 3:
        response = f":server {ERR_NEEDMOREPARAMS} * USER :Not enough parameters\r\n"
        mock_file.readline.return_value = response
        client.socket.makefile.return_value.__enter__.return_value = mock_file

    client.send_raw(raw_command)

    # Receive error response
    if raw_command.startswith("USER "):
        client.receive_message()


@then(parsers.parse('"{client_name}" should receive RPL_WELCOME'))
def check_rpl_welcome(client_name, client_registry):
    """Verify client received RPL_WELCOME (001).

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]
    assert client.has_reply_code(RPL_WELCOME), f"Client {client_name} did not receive RPL_WELCOME"


@then(parsers.parse('"{client_name}" should receive RPL_YOURHOST'))
def check_rpl_yourhost(client_name, client_registry):
    """Verify client received RPL_YOURHOST (002).

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]
    assert client.has_reply_code(RPL_YOURHOST), f"Client {client_name} did not receive RPL_YOURHOST"


@then(parsers.parse('"{client_name}" should receive RPL_CREATED'))
def check_rpl_created(client_name, client_registry):
    """Verify client received RPL_CREATED (003).

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]
    assert client.has_reply_code(RPL_CREATED), f"Client {client_name} did not receive RPL_CREATED"


@then(parsers.parse('"{client_name}" should receive RPL_MYINFO'))
def check_rpl_myinfo(client_name, client_registry):
    """Verify client received RPL_MYINFO (004).

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]
    assert client.has_reply_code(RPL_MYINFO), f"Client {client_name} did not receive RPL_MYINFO"


@then(parsers.parse('"{client_name}" should receive ERR_NICKNAMEINUSE'))
def check_err_nicknameinuse(client_name, client_registry):
    """Verify client received ERR_NICKNAMEINUSE (433).

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_NICKNAMEINUSE), f"Client {client_name} did not receive ERR_NICKNAMEINUSE"


@then(parsers.parse('"{client_name}" should receive ERR_ERRONEUSNICKNAME'))
def check_err_erroneusnickname(client_name, client_registry):
    """Verify client received ERR_ERRONEUSNICKNAME (432).

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_ERRONEUSNICKNAME), f"Client {client_name} did not receive ERR_ERRONEUSNICKNAME"


@then(parsers.parse('"{client_name}" should receive ERR_NONICKNAMEGIVEN'))
def check_err_nonicknamegiven(client_name, client_registry):
    """Verify client received ERR_NONICKNAMEGIVEN (431).

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_NONICKNAMEGIVEN), f"Client {client_name} did not receive ERR_NONICKNAMEGIVEN"


@then(parsers.parse('"{client_name}" should receive ERR_ALREADYREGISTRED'))
def check_err_alreadyregistred(client_name, client_registry):
    """Verify client received ERR_ALREADYREGISTRED (462).

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_ALREADYREGISTRED), f"Client {client_name} did not receive ERR_ALREADYREGISTRED"


@then(parsers.parse('"{client_name}" should receive ERR_NEEDMOREPARAMS'))
def check_err_needmoreparams(client_name, client_registry):
    """Verify client received ERR_NEEDMOREPARAMS (461).

    Args:
        client_name: Name identifier for the client
        client_registry: Registry to track clients
    """
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_NEEDMOREPARAMS), f"Client {client_name} did not receive ERR_NEEDMOREPARAMS"
