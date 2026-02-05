"""Integration test step definitions for Connection feature using real TCP."""
import time
from pytest_bdd import given, when, then, parsers
from tests.irc_client import IRCClient


@given("a running IRC server")
def running_server(irc_server):
    """Verify the IRC server is running."""
    # irc_server fixture already started the server
    return irc_server


@given(parsers.parse('a connected client "{client_name}"'))
def connected_client(client_name, client_registry, irc_server):
    """Create and connect a client to the real IRC server."""
    client = IRCClient(client_name)
    client.connect("localhost", irc_server)
    client_registry[client_name] = client
    time.sleep(0.05)  # Small delay for connection to stabilize
    return client


@given(parsers.parse('a registered client "{client_name}"'))
def registered_client(client_name, client_registry, irc_server):
    """Create, connect, and register a client."""
    client = IRCClient(client_name)
    client.connect("localhost", irc_server)

    # Register the client with NICK and USER
    client.send_nick(client_name)
    client.send_user(client_name, "0", "*", f"{client_name.capitalize()} User")

    # Read registration replies (001, 002, 003, 004)
    for _ in range(4):
        try:
            client.receive_message()
        except Exception:
            break

    client_registry[client_name] = client
    time.sleep(0.05)  # Small delay for registration to complete
    return client


@when(parsers.parse('"{client_name}" sends NICK ""'))
def send_empty_nick(client_name, client_registry):
    """Client sends NICK command with empty nickname."""
    client = client_registry[client_name]
    client.send_nick("")
    time.sleep(0.05)  # Allow server to process


@when(parsers.parse('"{client_name}" sends NICK "{nickname}"'))
def send_nick(client_name, nickname, client_registry):
    """Client sends NICK command."""
    client = client_registry[client_name]
    client.send_nick(nickname)
    time.sleep(0.05)  # Allow server to process


@when(parsers.parse('"{client_name}" sends USER "{username}" "{mode}" "{unused}" "{realname}"'))
def send_user(client_name, username, mode, unused, realname, client_registry):
    """Client sends USER command."""
    client = client_registry[client_name]
    client.send_user(username, mode, unused, realname)
    time.sleep(0.05)  # Allow server to process


@when(parsers.parse('"{client_name}" sends "{raw_command}"'))
def send_raw_command(client_name, raw_command, client_registry):
    """Client sends raw IRC command."""
    client = client_registry[client_name]
    client.send_raw(raw_command)
    time.sleep(0.05)  # Allow server to process


@then(parsers.parse('"{client_name}" should receive RPL_WELCOME'))
def check_welcome(client_name, client_registry):
    """Verify client received RPL_WELCOME (001)."""
    client = client_registry[client_name]
    # Read one message
    client.receive_message()
    assert client.has_reply_code("001"), f"Expected 001 (RPL_WELCOME) in messages: {client.messages}"


@then(parsers.parse('"{client_name}" should receive RPL_YOURHOST'))
def check_yourhost(client_name, client_registry):
    """Verify client received RPL_YOURHOST (002)."""
    client = client_registry[client_name]
    client.receive_message()
    assert client.has_reply_code("002"), f"Expected 002 (RPL_YOURHOST) in messages: {client.messages}"


@then(parsers.parse('"{client_name}" should receive RPL_CREATED'))
def check_created(client_name, client_registry):
    """Verify client received RPL_CREATED (003)."""
    client = client_registry[client_name]
    client.receive_message()
    assert client.has_reply_code("003"), f"Expected 003 (RPL_CREATED) in messages: {client.messages}"


@then(parsers.parse('"{client_name}" should receive RPL_MYINFO'))
def check_myinfo(client_name, client_registry):
    """Verify client received RPL_MYINFO (004)."""
    client = client_registry[client_name]
    client.receive_message()
    assert client.has_reply_code("004"), f"Expected 004 (RPL_MYINFO) in messages: {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_NICKNAMEINUSE'))
def check_nicknameinuse(client_name, client_registry):
    """Verify client received ERR_NICKNAMEINUSE (433)."""
    client = client_registry[client_name]
    client.receive_message()
    assert client.has_reply_code("433"), f"Expected 433 (ERR_NICKNAMEINUSE) in messages: {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_ERRONEUSNICKNAME'))
def check_erroneusnickname(client_name, client_registry):
    """Verify client received ERR_ERRONEUSNICKNAME (432)."""
    client = client_registry[client_name]
    client.receive_message()
    assert client.has_reply_code("432"), f"Expected 432 (ERR_ERRONEUSNICKNAME) in messages: {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_NONICKNAMEGIVEN'))
def check_nonicknamegiven(client_name, client_registry):
    """Verify client received ERR_NONICKNAMEGIVEN (431)."""
    client = client_registry[client_name]
    client.receive_message()
    assert client.has_reply_code("431"), f"Expected 431 (ERR_NONICKNAMEGIVEN) in messages: {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_ALREADYREGISTRED'))
def check_alreadyregistred(client_name, client_registry):
    """Verify client received ERR_ALREADYREGISTRED (462)."""
    client = client_registry[client_name]
    client.receive_message()
    assert client.has_reply_code("462"), f"Expected 462 (ERR_ALREADYREGISTRED) in messages: {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_NEEDMOREPARAMS'))
def check_needmoreparams(client_name, client_registry):
    """Verify client received ERR_NEEDMOREPARAMS (461)."""
    client = client_registry[client_name]
    client.receive_message()
    assert client.has_reply_code("461"), f"Expected 461 (ERR_NEEDMOREPARAMS) in messages: {client.messages}"
