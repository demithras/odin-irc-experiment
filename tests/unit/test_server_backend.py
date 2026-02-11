"""Tests for ServerBackend abstraction."""
import pytest
from tests.server_backend import MockBackend


class TestDisconnectionBackend:
    """Test suite for disconnection via MockBackend."""

    def test_mock_backend_send_quit(self):
        """Test MockBackend.send_quit delegates to process_quit."""
        backend = MockBackend()
        alice = backend.setup_registered_client("alice")
        bob = backend.setup_registered_client("bob")

        # Both join a channel
        backend.send_join("alice", "#test")
        backend.send_join("bob", "#test")

        # Alice quits
        backend.send_quit("alice", "Leaving")

        # Alice should have ERROR in messages
        assert any("ERROR" in m for m in alice.messages)

        # Bob should have QUIT broadcast in messages
        assert any(":alice!alice@localhost QUIT" in m for m in bob.messages)

    def test_mock_backend_simulate_disconnect(self):
        """Test MockBackend.simulate_disconnect for abnormal disconnection."""
        backend = MockBackend()
        alice = backend.setup_registered_client("alice")
        bob = backend.setup_registered_client("bob")

        # Both join a channel
        backend.send_join("alice", "#test")
        backend.send_join("bob", "#test")

        # Alice's connection drops
        backend.simulate_disconnect("alice")

        # Bob should have QUIT broadcast with "Connection" in reason
        quit_msgs = [m for m in bob.messages if ":alice!alice@localhost QUIT" in m]
        assert len(quit_msgs) == 1
        assert "Connection" in quit_msgs[0]

    def test_mock_backend_is_connection_closed(self):
        """Test MockBackend.is_connection_closed checks connection state."""
        backend = MockBackend()
        backend.setup_registered_client("alice")

        # Initially not closed
        assert not backend.is_connection_closed("alice")

        # After QUIT, should be closed
        backend.send_quit("alice", "Goodbye")
        assert backend.is_connection_closed("alice")

    def test_mock_backend_channel_exists(self):
        """Test MockBackend.channel_exists checks channel existence."""
        backend = MockBackend()
        backend.setup_registered_client("alice")

        # Channel doesn't exist initially
        assert not backend.channel_exists("#test")

        # After JOIN, should exist
        backend.send_join("alice", "#test")
        assert backend.channel_exists("#test")

        # After QUIT (last user), should not exist
        backend.send_quit("alice", "Leaving")
        assert not backend.channel_exists("#test")


def test_mock_backend_instantiation():
    """Test that MockBackend can be instantiated."""
    backend = MockBackend()
    assert backend is not None


def test_mock_backend_setup_client():
    """Test that setup_client creates and registers a client."""
    backend = MockBackend()
    client = backend.setup_client("alice")

    assert client is not None
    assert client.name == "alice"
    assert "alice" in backend.clients


def test_mock_backend_send_nick_valid():
    """Test send_nick with valid nickname returns empty list."""
    backend = MockBackend()
    backend.setup_client("alice")

    responses = backend.send_nick("alice", "alice")

    assert responses == []


def test_mock_backend_send_nick_empty():
    """Test send_nick with empty nickname returns ERR_NONICKNAMEGIVEN."""
    backend = MockBackend()
    backend.setup_client("alice")

    responses = backend.send_nick("alice", "")

    assert len(responses) == 1
    assert "431" in responses[0]  # ERR_NONICKNAMEGIVEN


def test_mock_backend_send_nick_duplicate():
    """Test send_nick with duplicate nickname returns ERR_NICKNAMEINUSE."""
    backend = MockBackend()
    backend.setup_client("alice")
    backend.setup_client("bob")

    # Alice registers first
    backend.send_nick("alice", "alice")

    # Bob tries to use same nickname
    responses = backend.send_nick("bob", "alice")

    assert len(responses) == 1
    assert "433" in responses[0]  # ERR_NICKNAMEINUSE


def test_mock_backend_send_user_nick_then_user():
    """Test registration with NICK then USER returns welcome sequence."""
    backend = MockBackend()
    backend.setup_client("alice")

    # Send NICK first
    nick_responses = backend.send_nick("alice", "alice")
    assert nick_responses == []

    # Send USER second - should trigger registration
    user_responses = backend.send_user("alice", "alice", "0", "*", "Alice Smith")
    assert len(user_responses) == 4
    assert "001" in user_responses[0]  # RPL_WELCOME
    assert "002" in user_responses[1]  # RPL_YOURHOST
    assert "003" in user_responses[2]  # RPL_CREATED
    assert "004" in user_responses[3]  # RPL_MYINFO


def test_mock_backend_send_user_user_then_nick():
    """Test registration with USER then NICK returns welcome sequence."""
    backend = MockBackend()
    backend.setup_client("bob")

    # Send USER first
    user_responses = backend.send_user("bob", "bob", "0", "*", "Bob Jones")
    assert user_responses == []

    # Send NICK second - should trigger registration
    nick_responses = backend.send_nick("bob", "bob")
    assert len(nick_responses) == 4
    assert "001" in nick_responses[0]  # RPL_WELCOME


def test_mock_backend_send_raw_incomplete_user():
    """Test send_raw with incomplete USER returns ERR_NEEDMOREPARAMS."""
    backend = MockBackend()
    backend.setup_client("frank")

    responses = backend.send_raw("frank", "USER frank")

    assert len(responses) == 1
    assert "461" in responses[0]  # ERR_NEEDMOREPARAMS


def test_mock_backend_setup_registered_client():
    """Test setup_registered_client creates and registers a client."""
    backend = MockBackend()

    client = backend.setup_registered_client("alice")

    assert client is not None
    assert client.name == "alice"
    # Client should have received welcome sequence
    assert client.has_reply_code("001")
    assert client.has_reply_code("002")
    assert client.has_reply_code("003")
    assert client.has_reply_code("004")


def test_mock_backend_send_join_first_user():
    """Test send_join for first user joining a channel."""
    backend = MockBackend()
    client = backend.setup_registered_client("alice")
    client.messages.clear()  # Clear welcome messages

    backend.send_join("alice", "#test")

    # Alice should have 3 messages: JOIN, RPL_NAMREPLY, RPL_ENDOFNAMES
    assert len(client.messages) == 3
    assert ":alice!alice@localhost JOIN #test" in client.messages[0]
    # RPL_NAMREPLY (353)
    namreply = [m for m in client.messages if "353" in m][0]
    assert "alice" in namreply
    # RPL_ENDOFNAMES (366)
    assert any("366" in m for m in client.messages)


def test_mock_backend_send_join_second_user_notifies_first():
    """Test send_join notifies existing members when second user joins."""
    backend = MockBackend()
    alice = backend.setup_registered_client("alice")
    bob = backend.setup_registered_client("bob")
    alice.messages.clear()
    bob.messages.clear()

    # Alice joins first
    backend.send_join("alice", "#lobby")
    alice.messages.clear()  # Clear alice's join messages

    # Bob joins second
    backend.send_join("bob", "#lobby")

    # Alice should receive bob's join notification
    assert len(alice.messages) == 1
    assert ":bob!bob@localhost JOIN #lobby" in alice.messages[0]

    # Bob should have 3 messages: JOIN, RPL_NAMREPLY (with both), RPL_ENDOFNAMES
    assert len(bob.messages) == 3
    namreply = [m for m in bob.messages if "353" in m][0]
    assert "alice" in namreply
    assert "bob" in namreply


def test_mock_backend_send_part_with_reason():
    """Test send_part notifies all members including leaver."""
    backend = MockBackend()
    alice = backend.setup_registered_client("alice")
    bob = backend.setup_registered_client("bob")
    alice.messages.clear()
    bob.messages.clear()

    # Both join channel
    backend.send_join("alice", "#test")
    backend.send_join("bob", "#test")
    alice.messages.clear()
    bob.messages.clear()

    # Alice leaves with reason
    backend.send_part("alice", "#test", "Goodbye")

    # Alice should receive PART message
    assert len(alice.messages) == 1
    assert ":alice!alice@localhost PART #test :Goodbye" in alice.messages[0]

    # Bob should receive PART notification
    assert len(bob.messages) == 1
    assert ":alice!alice@localhost PART #test :Goodbye" in bob.messages[0]


def test_mock_backend_get_client_channels():
    """Test get_client_channels returns channels a client is in."""
    backend = MockBackend()
    alice = backend.setup_registered_client("alice")
    alice.messages.clear()

    # Alice joins multiple channels
    backend.send_join("alice", "#test")
    backend.send_join("alice", "#lobby")
    backend.send_join("alice", "#random")

    channels = backend.get_client_channels("alice")

    assert len(channels) == 3
    assert "#test" in channels
    assert "#lobby" in channels
    assert "#random" in channels


def test_mock_backend_send_privmsg_to_channel():
    """Test send_privmsg broadcasts to channel members."""
    backend = MockBackend()
    alice = backend.setup_registered_client("alice")
    bob = backend.setup_registered_client("bob")
    alice.messages.clear()
    bob.messages.clear()

    # Both join channel
    backend.send_join("alice", "#test")
    backend.send_join("bob", "#test")
    alice.messages.clear()
    bob.messages.clear()

    # Alice sends message to channel
    backend.send_privmsg("alice", "#test", "Hello everyone!")

    # Alice should NOT receive echo
    assert len(alice.messages) == 0

    # Bob should receive the message
    assert len(bob.messages) == 1
    assert ":alice!alice@localhost PRIVMSG #test :Hello everyone!" in bob.messages[0]


def test_mock_backend_send_ping_with_token():
    """Test send_ping with token returns PONG and feeds to client."""
    backend = MockBackend()
    backend.setup_registered_client("alice")

    responses = backend.send_ping("alice", "12345")

    assert len(responses) == 1
    assert responses[0] == "PONG localhost :12345\r\n"
    # Client should have received the PONG
    alice = backend.clients["alice"]
    assert any("PONG localhost :12345" in msg for msg in alice.messages)


def test_mock_backend_send_pong_is_noop():
    """Test send_pong is a no-op and returns empty list."""
    backend = MockBackend()
    backend.setup_registered_client("alice")

    responses = backend.send_pong("alice", "anything")

    assert responses == []
