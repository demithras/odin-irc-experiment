"""Step definitions for keepalive feature."""
from pytest_bdd import scenarios, when, then, parsers


# Load scenarios from feature file
scenarios('../features/keepalive.feature')


# Import shared steps
from tests.steps.common_steps import *  # noqa: F401, F403
from tests.steps.messaging_steps import *  # noqa: F401, F403


@when(parsers.re(r'"(?P<client_name>\w+)" sends PING "(?P<token>.*)"'))
def client_sends_ping(server_backend, client_registry, client_name, token):
    """Client sends PING with token (allows empty token)."""
    responses = server_backend.send_ping(client_name, token)
    if responses:
        client_registry[client_name].feed_responses(responses)


@when(parsers.parse('"{client_name}" sends PONG "{token}"'))
def client_sends_pong(server_backend, client_name, token):
    """Client sends PONG with token (no-op)."""
    server_backend.send_pong(client_name, token)


@then(parsers.parse('"{client_name}" should not receive any error'))
def client_should_not_receive_error(client_registry, client_name):
    """Client should not receive any error codes."""
    client = client_registry[client_name]
    # Check for common error codes (4xx, 5xx)
    error_codes = ["4", "5"]
    for msg in client.messages:
        parts = msg.split()
        if len(parts) >= 2:
            code = parts[1]
            # Check if code starts with 4 or 5
            if any(code.startswith(ec) for ec in error_codes):
                assert False, f"Client received error: {msg}"
