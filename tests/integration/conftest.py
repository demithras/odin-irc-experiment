"""Pytest configuration for integration tests."""
import sys
import os
import pytest

# Add parent directory to path for step imports
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

# Import step definitions so they're registered
from steps import connection_steps_integration


@pytest.fixture
def client_registry():
    """Registry to track clients created during integration test scenarios."""
    registry = {}
    yield registry
    # Cleanup: close all client sockets
    for client in registry.values():
        if hasattr(client, 'socket') and client.socket:
            try:
                client.socket.close()
            except:
                pass
