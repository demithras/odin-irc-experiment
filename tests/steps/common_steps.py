"""Common step definitions shared across features."""
from pytest_bdd import given, parsers


@given("a running IRC server")
def running_irc_server(mock_server):
    """Background step: Ensure IRC server is running.

    Args:
        mock_server: Mock server fixture
    """
    # Server is already set up by fixture
    assert mock_server is not None
