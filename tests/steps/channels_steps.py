"""Step definitions for channel operations feature."""
from pytest_bdd import scenarios, when, then, given, parsers


# Load scenarios from feature file
scenarios('../features/channels.feature')


# Import shared steps
from tests.steps.common_steps import *  # noqa: F401, F403


@given(parsers.parse('"{client_name}" has joined "{channel}"'))
def client_has_joined_channel(server_backend, client_registry, client_name, channel):
    """Client has already joined a channel."""
    server_backend.send_join(client_name, channel)


@when(parsers.parse('"{client_name}" joins "{channel}"'))
def client_joins_channel(server_backend, client_registry, client_name, channel):
    """Client sends JOIN command."""
    server_backend.send_join(client_name, channel)


@when(parsers.parse('"{client_name}" sends PART "{channel}" with reason "{reason}"'))
def client_sends_part_with_reason(server_backend, client_registry, client_name, channel, reason):
    """Client sends PART command with reason."""
    server_backend.send_part(client_name, channel, reason)


@when(parsers.parse('"{client_name}" sends JOIN "{channel}"'))
def client_sends_join_raw(server_backend, client_registry, client_name, channel):
    """Client sends raw JOIN command (for testing invalid channel names)."""
    server_backend.send_join(client_name, channel)


@when(parsers.parse('"{client_name}" sends PART "{channel}"'))
def client_sends_part(server_backend, client_registry, client_name, channel):
    """Client sends PART command without reason."""
    server_backend.send_part(client_name, channel)


@then(parsers.parse('"{client_name}" should receive "{message}"'))
def client_should_receive_message(client_registry, client_name, message):
    """Client should have received an exact message."""
    client = client_registry[client_name]
    assert message in client.messages, f"Expected '{message}' not found in {client.messages}"


@then(parsers.parse('"{client_name}" should receive RPL_NAMREPLY for "{channel}" containing "{nicks}"'))
def client_should_receive_namreply(client_registry, client_name, channel, nicks):
    """Client should receive RPL_NAMREPLY (353) with expected nicks."""
    client = client_registry[client_name]
    namreply = [m for m in client.messages if "353" in m and channel in m]
    assert len(namreply) > 0, f"No RPL_NAMREPLY for {channel} in {client.messages}"
    for nick in nicks.split():
        assert nick in namreply[0], f"Expected '{nick}' not in {namreply[0]}"


@then(parsers.parse('"{client_name}" should receive RPL_ENDOFNAMES for "{channel}"'))
def client_should_receive_endofnames(client_registry, client_name, channel):
    """Client should receive RPL_ENDOFNAMES (366)."""
    client = client_registry[client_name]
    endofnames = [m for m in client.messages if "366" in m and channel in m]
    assert len(endofnames) > 0, f"No RPL_ENDOFNAMES for {channel} in {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_NOSUCHCHANNEL'))
def client_should_receive_err_nosuchchannel(client_registry, client_name):
    """Client should receive ERR_NOSUCHCHANNEL (403)."""
    client = client_registry[client_name]
    assert any("403" in m for m in client.messages), f"No ERR_NOSUCHCHANNEL in {client.messages}"


@then(parsers.parse('"{client_name}" should receive ERR_NOTONCHANNEL'))
def client_should_receive_err_notonchannel(client_registry, client_name):
    """Client should receive ERR_NOTONCHANNEL (442)."""
    client = client_registry[client_name]
    assert any("442" in m for m in client.messages), f"No ERR_NOTONCHANNEL in {client.messages}"


@then(parsers.parse('"{client_name}" should be in {count:d} channels'))
def client_should_be_in_n_channels(server_backend, client_registry, client_name, count):
    """Client should be in exactly N channels."""
    channels = server_backend.get_client_channels(client_name)
    assert len(channels) == count, f"Expected {count} channels, found {len(channels)}: {channels}"
