"""Unit tests for MockIRCServer."""
import unittest
from tests.mock_irc_server import MockIRCServer


class TestMockIRCServer(unittest.TestCase):
    """Test suite for MockIRCServer."""

    def test_server_initialization(self):
        """Test that MockIRCServer can be instantiated."""
        server = MockIRCServer()
        self.assertIsNotNone(server)

    def test_register_client_tracks_client(self):
        """Test that register_client() tracks a connected client."""
        server = MockIRCServer()
        server.register_client("alice")
        # Should be able to process commands for this client
        self.assertIn("alice", server.clients)

    def test_process_nick_stores_valid_nickname(self):
        """Test that process_nick() stores a valid nickname."""
        server = MockIRCServer()
        server.register_client("alice")
        responses = server.process_nick("alice", "alice_nick")
        # No error response for valid nickname
        self.assertIsNone(responses)
        # Nickname should be stored
        self.assertEqual(server.clients["alice"]["nick"], "alice_nick")

    def test_process_nick_empty_nickname_returns_error(self):
        """Test that process_nick() returns ERR_NONICKNAMEGIVEN for empty nickname."""
        server = MockIRCServer()
        server.register_client("alice")
        responses = server.process_nick("alice", "")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertIn("431", responses[0])  # ERR_NONICKNAMEGIVEN
        self.assertIn("No nickname given", responses[0])

    def test_process_nick_duplicate_nickname_returns_error(self):
        """Test that process_nick() returns ERR_NICKNAMEINUSE for duplicate nickname."""
        server = MockIRCServer()
        server.register_client("alice")
        server.register_client("bob")
        # Alice takes the nickname first
        server.process_nick("alice", "alice_nick")
        # Bob tries to use the same nickname
        responses = server.process_nick("bob", "alice_nick")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertIn("433", responses[0])  # ERR_NICKNAMEINUSE
        self.assertIn("alice_nick", responses[0])
        self.assertIn("Nickname is already in use", responses[0])

    def test_process_nick_invalid_format_starts_with_digit(self):
        """Test that process_nick() returns ERR_ERRONEUSNICKNAME for nickname starting with digit."""
        server = MockIRCServer()
        server.register_client("alice")
        responses = server.process_nick("alice", "123invalid")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertIn("432", responses[0])  # ERR_ERRONEUSNICKNAME
        self.assertIn("123invalid", responses[0])
        self.assertIn("Erroneous nickname", responses[0])

    def test_process_nick_invalid_format_has_spaces(self):
        """Test that process_nick() returns ERR_ERRONEUSNICKNAME for nickname with spaces."""
        server = MockIRCServer()
        server.register_client("alice")
        responses = server.process_nick("alice", "nick with spaces")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertIn("432", responses[0])  # ERR_ERRONEUSNICKNAME
        self.assertIn("nick with spaces", responses[0])
        self.assertIn("Erroneous nickname", responses[0])

    def test_process_nick_invalid_format_too_long(self):
        """Test that process_nick() returns ERR_ERRONEUSNICKNAME for nickname longer than 16 chars."""
        server = MockIRCServer()
        server.register_client("alice")
        responses = server.process_nick("alice", "verylongnickname123")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertIn("432", responses[0])  # ERR_ERRONEUSNICKNAME
        self.assertIn("verylongnickname123", responses[0])
        self.assertIn("Erroneous nickname", responses[0])

    def test_process_user_stores_user_info(self):
        """Test that process_user() stores user information."""
        server = MockIRCServer()
        server.register_client("alice")
        responses = server.process_user("alice", "alice_user", "0", "*", "Alice Smith")
        # No error for valid USER command
        self.assertIsNone(responses)
        # User info should be stored
        user_info = server.clients["alice"]["user"]
        self.assertEqual(user_info["username"], "alice_user")
        self.assertEqual(user_info["mode"], "0")
        self.assertEqual(user_info["unused"], "*")
        self.assertEqual(user_info["realname"], "Alice Smith")

    def test_process_user_already_registered_returns_error(self):
        """Test that process_user() returns ERR_ALREADYREGISTRED for already registered client."""
        server = MockIRCServer()
        server.register_client("alice")
        # Mark client as registered
        server.clients["alice"]["registered"] = True
        # Try to send USER again
        responses = server.process_user("alice", "alice2", "0", "*", "Alice Again")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertIn("462", responses[0])  # ERR_ALREADYREGISTRED
        self.assertIn("You may not reregister", responses[0])

    def test_get_welcome_sequence(self):
        """Test that get_welcome_sequence() returns 4 welcome messages."""
        server = MockIRCServer()
        messages = server.get_welcome_sequence("alice")
        self.assertEqual(len(messages), 4)
        # Check for the 4 reply codes
        self.assertIn("001", messages[0])  # RPL_WELCOME
        self.assertIn("002", messages[1])  # RPL_YOURHOST
        self.assertIn("003", messages[2])  # RPL_CREATED
        self.assertIn("004", messages[3])  # RPL_MYINFO
        # Check nickname appears in all messages
        for msg in messages:
            self.assertIn("alice", msg)

    def test_process_nick_then_user_triggers_welcome(self):
        """Test that NICK followed by USER triggers welcome sequence."""
        server = MockIRCServer()
        server.register_client("alice")
        # Send NICK first
        responses = server.process_nick("alice", "alice_nick")
        self.assertIsNone(responses)
        # Send USER second - should trigger welcome
        responses = server.process_user("alice", "alice", "0", "*", "Alice Smith")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 4)
        # Verify it's the welcome sequence
        self.assertIn("001", responses[0])
        # Client should be marked as registered
        self.assertTrue(server.clients["alice"]["registered"])

    def test_process_user_then_nick_triggers_welcome(self):
        """Test that USER followed by NICK triggers welcome sequence."""
        server = MockIRCServer()
        server.register_client("bob")
        # Send USER first
        responses = server.process_user("bob", "bob", "0", "*", "Bob Jones")
        self.assertIsNone(responses)
        # Send NICK second - should trigger welcome
        responses = server.process_nick("bob", "bob_nick")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 4)
        # Verify it's the welcome sequence
        self.assertIn("001", responses[0])
        # Client should be marked as registered
        self.assertTrue(server.clients["bob"]["registered"])

    def test_process_raw_incomplete_user_command(self):
        """Test that process_raw() returns ERR_NEEDMOREPARAMS for incomplete USER."""
        server = MockIRCServer()
        server.register_client("frank")
        # USER command needs at least 4 parameters
        responses = server.process_raw("frank", "USER frank")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertIn("461", responses[0])  # ERR_NEEDMOREPARAMS
        self.assertIn("USER", responses[0])
        self.assertIn("Not enough parameters", responses[0])
