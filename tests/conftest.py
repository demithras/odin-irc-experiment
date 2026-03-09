"""Pytest configuration and shared fixtures for BDD tests."""
import pytest
from unittest.mock import MagicMock
from tests.irc_client import IRCClient
import subprocess
import time
import socket
import os


def pytest_addoption(parser):
    """Add command-line options for pytest."""
    parser.addoption(
        "--real-server",
        action="store_true",
        default=False,
        help="Run tests against real Odin IRC server"
    )
    parser.addoption(
        "--python-server",
        action="store_true",
        default=False,
        help="Run tests against Python asyncio IRC server"
    )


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
    from tests.mock_irc_server import MockIRCServer
    return MockIRCServer()


@pytest.fixture
def server_backend(request):
    """Server backend abstraction - mock, real Odin, or Python server."""
    if request.config.getoption("--real-server") or request.config.getoption("--python-server"):
        # Need to ensure irc_server is running
        port = request.getfixturevalue("irc_server")
        from tests.server_backend import RealBackend
        return RealBackend(host="localhost", port=port)
    else:
        from tests.server_backend import MockBackend
        return MockBackend()


@pytest.fixture(scope="function")
def irc_server(request):
    """Start the IRC server as a subprocess for integration tests.

    Launches either the Odin binary (--real-server) or the Python asyncio
    server (--python-server).

    Yields the port number where the server is listening.
    """
    if request.config.getoption("--python-server"):
        # Python asyncio server
        pyserver_python = os.path.join(os.path.dirname(__file__), '..', 'pyserver', '.venv', 'bin', 'python')
        process = subprocess.Popen(
            [pyserver_python, '-m', 'irc_server'],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=os.path.join(os.path.dirname(__file__), '..', 'pyserver'),
        )
    else:
        # Odin binary
        server_path = os.path.join(os.path.dirname(__file__), '..', 'irc-server')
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
