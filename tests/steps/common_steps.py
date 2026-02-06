"""Common step definitions shared across features."""
from pytest_bdd import given, parsers
from tests.irc_client import IRCClient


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
