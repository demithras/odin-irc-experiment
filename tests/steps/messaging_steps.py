"""Step definitions for messaging feature."""
from pytest_bdd import scenarios, when, then, parsers


# Load scenarios from feature file
scenarios('../features/messaging.feature')


# Import shared steps
from tests.steps.common_steps import *  # noqa: F401, F403
from tests.steps.channels_steps import *  # noqa: F401, F403


@when(parsers.parse('"{client_name}" sends PRIVMSG to "{target}" with "{message_text}"'))
def client_sends_privmsg(server_backend, client_name, target, message_text):
    """Client sends PRIVMSG to target (channel or user)."""
    server_backend.send_privmsg(client_name, target, message_text)


@when(parsers.parse('"{client_name}" sends "{raw_command}"'))
def client_sends_raw_command(server_backend, client_registry, client_name, raw_command):
    """Client sends raw IRC command."""
    responses = server_backend.send_raw(client_name, raw_command)
    if responses:
        client_registry[client_name].feed_responses(responses)


@then(parsers.parse('"{client_name}" should receive "{message}"'))
def client_should_receive_exact_message(client_registry, client_name, message):
    """Client should receive exact message."""
    client = client_registry[client_name]
    assert message in client.messages, f"Expected '{message}' not in {client.messages}"


@then(parsers.parse('"{client_name}" should not receive a PRIVMSG echo'))
def client_should_not_receive_privmsg_echo(client_registry, client_name):
    """Client should not receive an echo of their own PRIVMSG."""
    client = client_registry[client_name]
    # Check that no message contains PRIVMSG from this client's nick
    nick = client_name
    privmsg_from_self = [m for m in client.messages if f":{nick}!" in m and "PRIVMSG" in m]
    assert len(privmsg_from_self) == 0, f"Client received echo: {privmsg_from_self}"


@then(parsers.parse('"{client_name}" should receive ERR_NOSUCHNICK'))
def client_should_receive_err_nosuchnick(client_registry, client_name):
    """Client should receive ERR_NOSUCHNICK (401)."""
    client = client_registry[client_name]
    assert any("401" in m for m in client.messages), f"No ERR_NOSUCHNICK in {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_NOSUCHCHANNEL'))
def client_should_receive_err_nosuchchannel(client_registry, client_name):
    """Client should receive ERR_NOSUCHCHANNEL (403)."""
    client = client_registry[client_name]
    assert any("403" in m for m in client.messages), f"No ERR_NOSUCHCHANNEL in {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_CANNOTSENDTOCHAN'))
def client_should_receive_err_cannotsendtochan(client_registry, client_name):
    """Client should receive ERR_CANNOTSENDTOCHAN (404)."""
    client = client_registry[client_name]
    assert any("404" in m for m in client.messages), f"No ERR_CANNOTSENDTOCHAN in {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_NORECIPIENT'))
def client_should_receive_err_norecipient(client_registry, client_name):
    """Client should receive ERR_NORECIPIENT (411)."""
    client = client_registry[client_name]
    assert any("411" in m for m in client.messages), f"No ERR_NORECIPIENT in {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_NOTEXTTOSEND'))
def client_should_receive_err_notexttosend(client_registry, client_name):
    """Client should receive ERR_NOTEXTTOSEND (412)."""
    client = client_registry[client_name]
    assert any("412" in m for m in client.messages), f"No ERR_NOTEXTTOSEND in {client.messages}"
