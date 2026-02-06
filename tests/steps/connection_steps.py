"""Step definitions for Connection and Registration feature."""
from pytest_bdd import scenarios, given, when, then, parsers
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
def running_irc_server(server_backend):
    """Background step: Ensure IRC server is running."""
    assert server_backend is not None


@given(parsers.parse('a connected client "{client_name}"'))
def connected_client(client_name, client_registry, server_backend):
    """Create a client connected to the server but not registered."""
    client = server_backend.setup_client(client_name)
    client_registry[client_name] = client


@given(parsers.parse('a registered client "{client_name}"'))
def registered_client(client_name, client_registry, server_backend):
    """Create a client that is fully registered."""
    client = server_backend.setup_registered_client(client_name)
    client_registry[client_name] = client


@when(parsers.re(r'"(?P<client_name>\w+)" sends NICK "(?P<nickname>.*)"'))
def send_nick(client_name, nickname, client_registry, server_backend):
    """Client sends NICK command."""
    client = client_registry[client_name]
    responses = server_backend.send_nick(client_name, nickname)
    if responses:
        client.feed_responses(responses)


@when(parsers.parse('"{client_name}" sends USER "{username}" "{mode}" "{unused}" "{realname}"'))
def send_user(client_name, username, mode, unused, realname, client_registry, server_backend):
    """Client sends USER command."""
    client = client_registry[client_name]
    responses = server_backend.send_user(client_name, username, mode, unused, realname)
    if responses:
        client.feed_responses(responses)


@when(parsers.parse('"{client_name}" sends "{raw_command}"'))
def send_raw_command(client_name, raw_command, client_registry, server_backend):
    """Client sends raw IRC command."""
    client = client_registry[client_name]
    responses = server_backend.send_raw(client_name, raw_command)
    if responses:
        client.feed_responses(responses)


@then(parsers.parse('"{client_name}" should receive RPL_WELCOME'))
def check_rpl_welcome(client_name, client_registry):
    """Verify client received RPL_WELCOME (001)."""
    client = client_registry[client_name]
    assert client.has_reply_code(RPL_WELCOME)


@then(parsers.parse('"{client_name}" should receive RPL_YOURHOST'))
def check_rpl_yourhost(client_name, client_registry):
    """Verify client received RPL_YOURHOST (002)."""
    client = client_registry[client_name]
    assert client.has_reply_code(RPL_YOURHOST)


@then(parsers.parse('"{client_name}" should receive RPL_CREATED'))
def check_rpl_created(client_name, client_registry):
    """Verify client received RPL_CREATED (003)."""
    client = client_registry[client_name]
    assert client.has_reply_code(RPL_CREATED)


@then(parsers.parse('"{client_name}" should receive RPL_MYINFO'))
def check_rpl_myinfo(client_name, client_registry):
    """Verify client received RPL_MYINFO (004)."""
    client = client_registry[client_name]
    assert client.has_reply_code(RPL_MYINFO)


@then(parsers.parse('"{client_name}" should receive ERR_NICKNAMEINUSE'))
def check_err_nicknameinuse(client_name, client_registry):
    """Verify client received ERR_NICKNAMEINUSE (433)."""
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_NICKNAMEINUSE)


@then(parsers.parse('"{client_name}" should receive ERR_ERRONEUSNICKNAME'))
def check_err_erroneusnickname(client_name, client_registry):
    """Verify client received ERR_ERRONEUSNICKNAME (432)."""
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_ERRONEUSNICKNAME)


@then(parsers.parse('"{client_name}" should receive ERR_NONICKNAMEGIVEN'))
def check_err_nonicknamegiven(client_name, client_registry):
    """Verify client received ERR_NONICKNAMEGIVEN (431)."""
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_NONICKNAMEGIVEN)


@then(parsers.parse('"{client_name}" should receive ERR_ALREADYREGISTRED'))
def check_err_alreadyregistred(client_name, client_registry):
    """Verify client received ERR_ALREADYREGISTRED (462)."""
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_ALREADYREGISTRED)


@then(parsers.parse('"{client_name}" should receive ERR_NEEDMOREPARAMS'))
def check_err_needmoreparams(client_name, client_registry):
    """Verify client received ERR_NEEDMOREPARAMS (461)."""
    client = client_registry[client_name]
    assert client.has_reply_code(ERR_NEEDMOREPARAMS)
