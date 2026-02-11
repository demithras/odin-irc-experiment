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


class TestDisconnection(unittest.TestCase):
    """Test suite for disconnection behavior."""

    def test_process_quit_sends_error_to_quitter(self):
        """Test that process_quit() sends ERROR to quitting client."""
        server = MockIRCServer()
        server.register_client("alice")
        server.process_nick("alice", "alice")
        server.process_user("alice", "alice", "0", "*", "Alice User")

        result = server.process_quit("alice", "Going away")

        # Should return ERROR for quitting client
        self.assertIsNotNone(result["quitter_responses"])
        self.assertEqual(len(result["quitter_responses"]), 1)
        self.assertIn("ERROR", result["quitter_responses"][0])
        self.assertIn("Going away", result["quitter_responses"][0])

    def test_process_quit_broadcasts_to_peers(self):
        """Test that process_quit() broadcasts QUIT to channel members."""
        server = MockIRCServer()
        server.register_client("alice")
        server.register_client("bob")
        server.process_nick("alice", "alice")
        server.process_user("alice", "alice", "0", "*", "Alice User")
        server.process_nick("bob", "bob")
        server.process_user("bob", "bob", "0", "*", "Bob User")

        # Both join a channel
        server.process_join("alice", "#test")
        server.process_join("bob", "#test")

        result = server.process_quit("alice", "Goodbye")

        # Bob should receive QUIT broadcast
        self.assertIn("bob", result["member_responses"])
        self.assertEqual(len(result["member_responses"]["bob"]), 1)
        quit_msg = result["member_responses"]["bob"][0]
        self.assertIn(":alice!alice@localhost QUIT :Goodbye", quit_msg)

    def test_process_quit_destroys_empty_channel(self):
        """Test that process_quit() removes empty channels."""
        server = MockIRCServer()
        server.register_client("alice")
        server.process_nick("alice", "alice")
        server.process_user("alice", "alice", "0", "*", "Alice User")

        # Alice joins and is the only member
        server.process_join("alice", "#temp")
        self.assertIn("#temp", server.channels)

        # Alice quits
        server.process_quit("alice", "Leaving")

        # Channel should be destroyed
        self.assertNotIn("#temp", server.channels)

    def test_process_quit_before_registration_no_broadcast(self):
        """Test that process_quit() sends ERROR but no broadcast if not registered."""
        server = MockIRCServer()
        server.register_client("dave")

        result = server.process_quit("dave", "Changed my mind")

        # Should send ERROR to quitter
        self.assertIsNotNone(result["quitter_responses"])
        self.assertIn("ERROR", result["quitter_responses"][0])

        # Should NOT broadcast QUIT (no peers)
        self.assertEqual(len(result["member_responses"]), 0)

    def test_simulate_connection_drop_broadcasts_quit(self):
        """Test that simulate_connection_drop() broadcasts QUIT with default reason."""
        server = MockIRCServer()
        server.register_client("alice")
        server.register_client("bob")
        server.process_nick("alice", "alice")
        server.process_user("alice", "alice", "0", "*", "Alice User")
        server.process_nick("bob", "bob")
        server.process_user("bob", "bob", "0", "*", "Bob User")

        # Both join a channel
        server.process_join("alice", "#test")
        server.process_join("bob", "#test")

        result = server.simulate_connection_drop("alice")

        # Bob should receive QUIT with "Connection" in reason
        self.assertIn("bob", result["member_responses"])
        quit_msg = result["member_responses"]["bob"][0]
        self.assertIn(":alice!alice@localhost QUIT", quit_msg)
        self.assertIn("Connection", quit_msg)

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

    def test_server_initializes_channels_dict(self):
        """Test that MockIRCServer initializes with empty channels dict."""
        server = MockIRCServer()
        self.assertIsNotNone(server.channels)
        self.assertEqual(server.channels, {})

    def test_validate_channel_name_valid(self):
        """Test that validate_channel_name() returns True for valid channel names."""
        server = MockIRCServer()
        self.assertTrue(server.validate_channel_name("#test"))
        self.assertTrue(server.validate_channel_name("#lobby"))
        self.assertTrue(server.validate_channel_name("#random123"))

    def test_validate_channel_name_invalid_no_hash(self):
        """Test that validate_channel_name() returns False for channel without #."""
        server = MockIRCServer()
        self.assertFalse(server.validate_channel_name("invalid"))
        self.assertFalse(server.validate_channel_name("test"))

    def test_process_join_invalid_channel_name_returns_error(self):
        """Test that process_join() returns ERR_NOSUCHCHANNEL for invalid channel name."""
        server = MockIRCServer()
        server.register_client("alice")
        server.process_nick("alice", "alice")
        result = server.process_join("alice", "invalid")
        # Should return error for joiner
        self.assertIsNotNone(result)
        self.assertIn("joiner_responses", result)
        self.assertEqual(len(result["joiner_responses"]), 1)
        self.assertIn("403", result["joiner_responses"][0])  # ERR_NOSUCHCHANNEL
        self.assertIn("invalid", result["joiner_responses"][0])

    def test_process_join_first_user_creates_channel(self):
        """Test that process_join() creates a new channel when first user joins."""
        server = MockIRCServer()
        server.register_client("alice")
        server.process_nick("alice", "alice")
        result = server.process_join("alice", "#test")
        # Channel should exist
        self.assertIn("#test", server.channels)
        # Alice should be in the channel
        self.assertIn("alice", server.channels["#test"])
        # Should get JOIN echo, RPL_NAMREPLY, RPL_ENDOFNAMES
        self.assertEqual(len(result["joiner_responses"]), 3)
        # JOIN echo
        self.assertIn(":alice!alice@localhost JOIN #test\r\n", result["joiner_responses"])
        # RPL_NAMREPLY (353)
        namreply = [r for r in result["joiner_responses"] if "353" in r]
        self.assertEqual(len(namreply), 1)
        self.assertIn("alice", namreply[0])
        # RPL_ENDOFNAMES (366)
        endofnames = [r for r in result["joiner_responses"] if "366" in r]
        self.assertEqual(len(endofnames), 1)
        # No other members to notify
        self.assertEqual(result["member_responses"], {})

    def test_process_join_second_user_joins_existing_channel(self):
        """Test that process_join() notifies existing members when second user joins."""
        server = MockIRCServer()
        server.register_client("alice")
        server.register_client("bob")
        server.process_nick("alice", "alice")
        server.process_nick("bob", "bob")
        # Alice joins first
        server.process_join("alice", "#lobby")
        # Bob joins second
        result = server.process_join("bob", "#lobby")
        # Both should be in channel
        self.assertIn("alice", server.channels["#lobby"])
        self.assertIn("bob", server.channels["#lobby"])
        # Bob gets JOIN echo, RPL_NAMREPLY with both nicks, RPL_ENDOFNAMES
        self.assertEqual(len(result["joiner_responses"]), 3)
        # Bob's RPL_NAMREPLY should contain both alice and bob
        namreply = [r for r in result["joiner_responses"] if "353" in r][0]
        self.assertIn("alice", namreply)
        self.assertIn("bob", namreply)
        # Alice should receive JOIN notification
        self.assertIn("alice", result["member_responses"])
        self.assertEqual(len(result["member_responses"]["alice"]), 1)
        self.assertIn(":bob!bob@localhost JOIN #lobby\r\n", result["member_responses"]["alice"])

    def test_process_part_nonexistent_channel_returns_error(self):
        """Test that process_part() returns ERR_NOSUCHCHANNEL for non-existent channel."""
        server = MockIRCServer()
        server.register_client("alice")
        server.process_nick("alice", "alice")
        result = server.process_part("alice", "#nonexistent", None)
        # Should return error
        self.assertIsNotNone(result)
        self.assertIn("leaver_responses", result)
        self.assertEqual(len(result["leaver_responses"]), 1)
        self.assertIn("403", result["leaver_responses"][0])  # ERR_NOSUCHCHANNEL
        self.assertIn("#nonexistent", result["leaver_responses"][0])

    def test_process_part_not_in_channel_returns_error(self):
        """Test that process_part() returns ERR_NOTONCHANNEL if client not in channel."""
        server = MockIRCServer()
        server.register_client("alice")
        server.register_client("bob")
        server.process_nick("alice", "alice")
        server.process_nick("bob", "bob")
        # Bob joins channel, alice does not
        server.process_join("bob", "#test")
        # Alice tries to leave channel she's not in
        result = server.process_part("alice", "#test", None)
        # Should return error
        self.assertEqual(len(result["leaver_responses"]), 1)
        self.assertIn("442", result["leaver_responses"][0])  # ERR_NOTONCHANNEL
        self.assertIn("#test", result["leaver_responses"][0])

    def test_process_part_successful_with_reason(self):
        """Test that process_part() successfully removes client and notifies others."""
        server = MockIRCServer()
        server.register_client("alice")
        server.register_client("bob")
        server.process_nick("alice", "alice")
        server.process_nick("bob", "bob")
        # Both join channel
        server.process_join("alice", "#test")
        server.process_join("bob", "#test")
        # Alice leaves with reason
        result = server.process_part("alice", "#test", "Goodbye")
        # Alice should not be in channel anymore
        self.assertNotIn("alice", server.channels["#test"])
        # Bob should still be in channel
        self.assertIn("bob", server.channels["#test"])
        # Alice gets PART message
        self.assertEqual(len(result["leaver_responses"]), 1)
        self.assertIn(":alice!alice@localhost PART #test :Goodbye\r\n", result["leaver_responses"])
        # Bob gets PART notification
        self.assertIn("bob", result["member_responses"])
        self.assertEqual(len(result["member_responses"]["bob"]), 1)
        self.assertIn(":alice!alice@localhost PART #test :Goodbye\r\n", result["member_responses"]["bob"])

    def test_process_privmsg_channel_broadcasts_to_members(self):
        """Test that process_privmsg() broadcasts channel messages to all members except sender."""
        server = MockIRCServer()
        server.register_client("alice")
        server.register_client("bob")
        server.process_nick("alice", "alice")
        server.process_nick("bob", "bob")
        # Both join channel
        server.process_join("alice", "#test")
        server.process_join("bob", "#test")
        # Alice sends message to channel
        result = server.process_privmsg("alice", "#test", "Hello everyone!")
        # Alice should NOT receive the message (no echo)
        self.assertIsNone(result["sender_responses"])
        # Bob should receive the message
        self.assertIn("bob", result["member_responses"])
        self.assertEqual(len(result["member_responses"]["bob"]), 1)
        self.assertIn(":alice!alice@localhost PRIVMSG #test :Hello everyone!\r\n", result["member_responses"]["bob"])

    def test_process_privmsg_direct_message_to_user(self):
        """Test that process_privmsg() delivers direct messages to target user."""
        server = MockIRCServer()
        server.register_client("alice")
        server.register_client("bob")
        server.process_nick("alice", "alice")
        server.process_nick("bob", "bob")
        # Alice sends DM to bob
        result = server.process_privmsg("alice", "bob", "Hi Bob, private message")
        # Alice should NOT receive echo
        self.assertIsNone(result["sender_responses"])
        # Bob should receive the message
        self.assertIn("bob", result["member_responses"])
        self.assertEqual(len(result["member_responses"]["bob"]), 1)
        self.assertIn(":alice!alice@localhost PRIVMSG bob :Hi Bob, private message\r\n", result["member_responses"]["bob"])

    def test_process_privmsg_nonexistent_user_returns_error(self):
        """Test that process_privmsg() returns ERR_NOSUCHNICK for non-existent user."""
        server = MockIRCServer()
        server.register_client("alice")
        server.process_nick("alice", "alice")
        # Alice tries to send to non-existent user
        result = server.process_privmsg("alice", "nonexistent", "Hello?")
        # Alice should receive error
        self.assertIsNotNone(result["sender_responses"])
        self.assertEqual(len(result["sender_responses"]), 1)
        self.assertIn("401", result["sender_responses"][0])  # ERR_NOSUCHNICK
        self.assertIn("nonexistent", result["sender_responses"][0])
        # No one else receives anything
        self.assertEqual(result["member_responses"], {})

    def test_process_privmsg_nonexistent_channel_returns_error(self):
        """Test that process_privmsg() returns ERR_NOSUCHCHANNEL for non-existent channel."""
        server = MockIRCServer()
        server.register_client("alice")
        server.process_nick("alice", "alice")
        # Alice tries to send to non-existent channel
        result = server.process_privmsg("alice", "#nonexistent", "Hello?")
        # Alice should receive error
        self.assertIsNotNone(result["sender_responses"])
        self.assertEqual(len(result["sender_responses"]), 1)
        self.assertIn("403", result["sender_responses"][0])  # ERR_NOSUCHCHANNEL
        self.assertIn("#nonexistent", result["sender_responses"][0])
        # No one else receives anything
        self.assertEqual(result["member_responses"], {})

    def test_process_privmsg_not_in_channel_returns_error(self):
        """Test that process_privmsg() returns ERR_CANNOTSENDTOCHAN if sender not in channel."""
        server = MockIRCServer()
        server.register_client("alice")
        server.register_client("bob")
        server.process_nick("alice", "alice")
        server.process_nick("bob", "bob")
        # Bob joins channel, alice does not
        server.process_join("bob", "#private")
        # Alice tries to send to channel she's not in
        result = server.process_privmsg("alice", "#private", "Let me in!")
        # Alice should receive error
        self.assertIsNotNone(result["sender_responses"])
        self.assertEqual(len(result["sender_responses"]), 1)
        self.assertIn("404", result["sender_responses"][0])  # ERR_CANNOTSENDTOCHAN
        self.assertIn("#private", result["sender_responses"][0])
        # No one else receives anything
        self.assertEqual(result["member_responses"], {})

    def test_process_raw_privmsg_no_recipient_returns_error(self):
        """Test that process_raw() returns ERR_NORECIPIENT for PRIVMSG without recipient."""
        server = MockIRCServer()
        server.register_client("alice")
        server.process_nick("alice", "alice")
        # Send PRIVMSG with no parameters
        responses = server.process_raw("alice", "PRIVMSG")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertIn("411", responses[0])  # ERR_NORECIPIENT
        self.assertIn("No recipient given", responses[0])

    def test_process_raw_privmsg_no_text_returns_error(self):
        """Test that process_raw() returns ERR_NOTEXTTOSEND for PRIVMSG without text."""
        server = MockIRCServer()
        server.register_client("alice")
        server.process_nick("alice", "alice")
        # Send PRIVMSG with recipient but no text
        responses = server.process_raw("alice", "PRIVMSG bob")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertIn("412", responses[0])  # ERR_NOTEXTTOSEND
        self.assertIn("No text to send", responses[0])

    def test_process_ping_with_token_returns_pong(self):
        """Test that process_ping() returns PONG with token."""
        server = MockIRCServer()
        server.register_client("alice")
        responses = server.process_ping("alice", "12345")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertEqual(responses[0], "PONG localhost :12345\r\n")

    def test_process_ping_with_empty_token_returns_pong_without_colon(self):
        """Test that process_ping() returns PONG without colon for empty token."""
        server = MockIRCServer()
        server.register_client("alice")
        responses = server.process_ping("alice", "")
        self.assertIsNotNone(responses)
        self.assertEqual(len(responses), 1)
        self.assertEqual(responses[0], "PONG localhost\r\n")

    def test_process_pong_is_noop(self):
        """Test that process_pong() is a no-op and returns None."""
        server = MockIRCServer()
        server.register_client("alice")
        responses = server.process_pong("alice", "anything")
        self.assertIsNone(responses)
