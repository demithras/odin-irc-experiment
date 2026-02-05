"""Pytest configuration and shared fixtures for BDD tests."""
import pytest
from unittest.mock import MagicMock
from tests.irc_client import IRCClient


@pytest.fixture
def server_config():
    """Configuration for IRC server under test."""
    return {
        "host": "localhost",
        "port": 6667
    }


@pytest.fixture
def client_registry():
    """Registry to track clients created during test scenarios."""
    registry = {}
    yield registry
    # Cleanup happens automatically when test ends


@pytest.fixture
def mock_server():
    """Mock IRC server for testing."""
    server = MagicMock()
    # Simulate server responses
    server.registered_clients = set()
    return server
