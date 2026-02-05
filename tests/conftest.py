"""Pytest configuration and shared fixtures for BDD tests."""
import pytest
from unittest.mock import MagicMock
from tests.irc_client import IRCClient
import subprocess
import time
import socket
import os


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


@pytest.fixture(scope="function")
def irc_server():
    """Start the IRC server binary as a subprocess for integration tests.

    Yields the port number where the server is listening.
    """
    # Path to the server binary
    server_path = os.path.join(os.path.dirname(__file__), '..', 'irc-server')

    # Start the server process
    process = subprocess.Popen(
        [server_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # Wait for server to be ready (port 6667)
    port = 6667
    max_attempts = 20
    for attempt in range(max_attempts):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(0.5)
            sock.connect(('localhost', port))
            sock.close()
            break
        except (ConnectionRefusedError, OSError):
            time.sleep(0.1)
            if attempt == max_attempts - 1:
                process.kill()
                stdout, stderr = process.communicate()
                raise RuntimeError(f"Server failed to start.\nStdout: {stdout}\nStderr: {stderr}")

    yield port

    # Shutdown server
    process.terminate()
    try:
        process.wait(timeout=2)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
