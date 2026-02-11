"""Step definitions for Client Disconnection feature."""
from pytest_bdd import scenarios, when, then, parsers


# Load scenarios from feature file
scenarios('../features/disconnection.feature')


# Import shared steps
from tests.steps.common_steps import *  # noqa: F401, F403
from tests.steps.channels_steps import *  # noqa: F401, F403


@when(parsers.parse('"{client_name}" sends QUIT with reason "{reason}"'))
def client_sends_quit_with_reason(server_backend, client_name, reason):
    """Client sends QUIT command with custom reason."""
    server_backend.send_quit(client_name, reason)


@when(parsers.parse('"{client_name}" sends QUIT with no reason'))
def client_sends_quit_no_reason(server_backend, client_name):
    """Client sends QUIT command without reason."""
    server_backend.send_quit(client_name)


@when(parsers.parse('"{client_name}" connection drops unexpectedly'))
def client_connection_drops(server_backend, client_name):
    """Simulate abnormal disconnection for client."""
    server_backend.simulate_disconnect(client_name)


@then(parsers.parse('"{client_name}" connection should be closed'))
def connection_should_be_closed(server_backend, client_name):
    """Verify client connection is closed."""
    assert server_backend.is_connection_closed(client_name)


@then(parsers.parse('channel "{channel}" should not exist'))
def channel_should_not_exist(server_backend, channel):
    """Verify channel has been destroyed."""
    assert not server_backend.channel_exists(channel)


@then('no QUIT should be broadcast')
def no_quit_broadcast(client_registry):
    """Verify no QUIT messages were broadcast."""
    for client in client_registry.values():
        quit_msgs = [m for m in client.messages if "QUIT" in m and "ERROR" not in m]
        assert len(quit_msgs) == 0


@then(parsers.parse('"{client_name}" should be removed from all channels'))
def client_removed_from_all_channels(server_backend, client_name):
    """Verify client is not in any channels."""
    channels = server_backend.get_client_channels(client_name)
    assert len(channels) == 0


@then(parsers.parse('"{client_name}" should receive "{message}" containing "{substring}"'))
def client_should_receive_message_containing(client_registry, client_name, message, substring):
    """Verify client received a message containing specific substring."""
    client = client_registry[client_name]
    matching = [m for m in client.messages if message.split()[0] in m and substring in m]
    assert len(matching) > 0, f"Expected message with '{substring}' not found in {client.messages}"
