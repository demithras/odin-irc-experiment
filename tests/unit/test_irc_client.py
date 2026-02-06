"""Unit tests for IRCClient helper class."""
import unittest
from unittest.mock import MagicMock, patch
from tests.irc_client import IRCClient


class TestIRCClient(unittest.TestCase):
    """Test suite for IRCClient."""

    def test_client_initialization(self):
        """Test that IRCClient can be instantiated."""
        client = IRCClient("alice")
        self.assertEqual(client.name, "alice")
        self.assertIsNone(client.socket)

    @patch('socket.create_connection')
    def test_connect_creates_socket(self, mock_create_connection):
        """Test that connect() creates a socket connection."""
        mock_socket = MagicMock()
        mock_create_connection.return_value = mock_socket

        client = IRCClient("alice")
        client.connect("localhost", 6667)

        mock_create_connection.assert_called_once_with(("localhost", 6667))
        self.assertEqual(client.socket, mock_socket)

    def test_send_nick_format(self):
        """Test that send_nick() sends NICK command with correct format."""
        mock_socket = MagicMock()
        client = IRCClient("alice")
        client.socket = mock_socket

        client.send_nick("alice")

        mock_socket.sendall.assert_called_once_with(b"NICK alice\r\n")

    def test_send_user_format(self):
        """Test that send_user() sends USER command with correct format."""
        mock_socket = MagicMock()
        client = IRCClient("alice")
        client.socket = mock_socket

        client.send_user("alice", "0", "*", "Alice Smith")

        mock_socket.sendall.assert_called_once_with(b"USER alice 0 * :Alice Smith\r\n")

    def test_send_raw_adds_crlf(self):
        """Test that send_raw() adds CRLF to raw command."""
        mock_socket = MagicMock()
        client = IRCClient("alice")
        client.socket = mock_socket

        client.send_raw("USER frank")

        mock_socket.sendall.assert_called_once_with(b"USER frank\r\n")

    def test_receive_message_returns_line(self):
        """Test that receive_message() returns a single line from socket."""
        mock_socket = MagicMock()
        mock_socket.makefile.return_value.__enter__.return_value.readline.return_value = ":server 001 alice :Welcome\r\n"

        client = IRCClient("alice")
        client.socket = mock_socket

        message = client.receive_message()

        self.assertEqual(message, ":server 001 alice :Welcome")

    def test_messages_buffer_initialized_empty(self):
        """Test that client initializes with empty messages buffer."""
        client = IRCClient("alice")
        self.assertEqual(client.messages, [])

    def test_receive_message_stores_in_buffer(self):
        """Test that receive_message() stores messages in buffer."""
        mock_socket = MagicMock()
        mock_file = MagicMock()
        mock_file.readline.return_value = ":server 001 alice :Welcome\r\n"
        mock_socket.makefile.return_value.__enter__.return_value = mock_file

        client = IRCClient("alice")
        client.socket = mock_socket

        client.receive_message()

        self.assertEqual(len(client.messages), 1)
        self.assertEqual(client.messages[0], ":server 001 alice :Welcome")

    def test_has_reply_code_finds_numeric_reply(self):
        """Test that has_reply_code() finds numeric reply codes."""
        client = IRCClient("alice")
        client.messages = [
            ":server 001 alice :Welcome",
            ":server 002 alice :Your host",
            ":server 433 * alice :Nickname in use"
        ]

        self.assertTrue(client.has_reply_code("001"))
        self.assertTrue(client.has_reply_code("002"))
        self.assertTrue(client.has_reply_code("433"))
        self.assertFalse(client.has_reply_code("004"))

    def test_feed_responses_adds_to_message_buffer(self):
        """Test that feed_responses() adds messages to the buffer."""
        client = IRCClient("alice")
        responses = [
            ":server 001 alice :Welcome\r\n",
            ":server 002 alice :Your host\r\n"
        ]
        client.feed_responses(responses)
        self.assertEqual(len(client.messages), 2)
        self.assertEqual(client.messages[0], ":server 001 alice :Welcome")
        self.assertEqual(client.messages[1], ":server 002 alice :Your host")
