"""Simple integration test to verify the server works."""
import pytest
from tests.irc_client import IRCClient
import time


def test_server_accepts_connection(irc_server):
    """Test that the server accepts a TCP connection."""
    client = IRCClient("test")
    client.connect("localhost", irc_server)
    assert client.socket is not None
    client.socket.close()


def test_server_registration_nick_then_user(irc_server):
    """Test successful registration with NICK then USER."""
    client = IRCClient("alice")
    client.connect("localhost", irc_server)

    # Send NICK
    client.send_nick("alice")
    time.sleep(0.1)

    # Send USER
    client.send_user("alice", "0", "*", "Alice Smith")
    time.sleep(0.1)

    # Read welcome sequence
    for i in range(4):
        msg = client.receive_message()
        print(f"Message {i+1}: {msg}")

    # Check for welcome replies
    assert client.has_reply_code("001"), f"Expected 001 in messages: {client.messages}"
    assert client.has_reply_code("002"), f"Expected 002 in messages: {client.messages}"
    assert client.has_reply_code("003"), f"Expected 003 in messages: {client.messages}"
    assert client.has_reply_code("004"), f"Expected 004 in messages: {client.messages}"

    client.socket.close()


def test_nickname_already_in_use(irc_server):
    """Test that server rejects duplicate nicknames with ERR_NICKNAMEINUSE (433)."""
    # Register first client "alice"
    alice = IRCClient("alice")
    alice.connect("localhost", irc_server)
    alice.send_nick("alice")
    time.sleep(0.05)
    alice.send_user("alice", "0", "*", "Alice Smith")
    time.sleep(0.1)

    # Read alice's welcome messages
    for _ in range(4):
        alice.receive_message()

    # Try to register second client with same nickname "alice"
    bob = IRCClient("bob")
    bob.connect("localhost", irc_server)
    bob.send_nick("alice")  # Try to use alice's nickname
    time.sleep(0.1)

    # Read response - should be ERR_NICKNAMEINUSE (433)
    msg = bob.receive_message()
    print(f"Bob's message: {msg}")

    assert bob.has_reply_code("433"), f"Expected 433 (ERR_NICKNAMEINUSE) in messages: {bob.messages}"

    alice.socket.close()
    bob.socket.close()


def test_invalid_nickname_format(irc_server):
    """Test that server rejects invalid nickname formats with ERR_ERRONEUSNICKNAME (432)."""
    client = IRCClient("charlie")
    client.connect("localhost", irc_server)
    # Set socket timeout to avoid hanging
    client.socket.settimeout(2.0)

    # Test 1: Nickname starting with digit
    client.send_nick("123invalid")
    time.sleep(0.1)
    try:
        msg1 = client.receive_message()
        print(f"Test 1 (digit): {msg1}")
        assert client.has_reply_code("432"), f"Expected 432 for digit-start nickname: {client.messages}"
    except Exception as e:
        print(f"Test 1 failed to receive message: {e}")
        raise

    # Test 2: Nickname with spaces
    client.messages = []  # Clear messages
    client.send_nick("nick with spaces")
    time.sleep(0.1)
    try:
        msg2 = client.receive_message()
        print(f"Test 2 (spaces): {msg2}")
        assert client.has_reply_code("432"), f"Expected 432 for nickname with spaces: {client.messages}"
    except Exception as e:
        print(f"Test 2 failed to receive message: {e}")
        raise

    # Test 3: Nickname too long (>16 chars)
    client.messages = []  # Clear messages
    client.send_nick("verylongnickname123")  # 21 characters, limit is 16
    time.sleep(0.1)
    try:
        msg3 = client.receive_message()
        print(f"Test 3 (too long): {msg3}")
        assert client.has_reply_code("432"), f"Expected 432 for too-long nickname: {client.messages}"
    except Exception as e:
        print(f"Test 3 failed to receive message: {e}")
        raise

    # Test 4: Nickname with special characters (RFC 2812 violation)
    client.messages = []
    client.send_nick("nick!user")
    time.sleep(0.1)
    try:
        msg4 = client.receive_message()
        print(f"Test 4 (special chars): {msg4}")
        assert client.has_reply_code("432"), f"Expected 432 for nickname with !: {client.messages}"
    except Exception as e:
        print(f"Test 4 failed to receive message: {e}")
        raise

    client.socket.close()


def test_missing_nickname(irc_server):
    """Test that server rejects empty NICK with ERR_NONICKNAMEGIVEN (431)."""
    client = IRCClient("dave")
    client.connect("localhost", irc_server)
    client.socket.settimeout(2.0)

    # Send NICK with empty parameter
    client.send_nick("")
    time.sleep(0.1)

    msg = client.receive_message()
    print(f"Empty NICK response: {msg}")

    assert client.has_reply_code("431"), f"Expected 431 (ERR_NONICKNAMEGIVEN) in messages: {client.messages}"

    client.socket.close()


def test_duplicate_user_command(irc_server):
    """Test that server rejects USER after registration with ERR_ALREADYREGISTRED (462)."""
    client = IRCClient("eve")
    client.connect("localhost", irc_server)
    client.socket.settimeout(2.0)

    # Register the client
    client.send_nick("eve")
    time.sleep(0.05)
    client.send_user("eve", "0", "*", "Eve User")
    time.sleep(0.1)

    # Read welcome messages (001, 002, 003, 004)
    for _ in range(4):
        client.receive_message()

    # Try sending USER again after registration
    client.messages = []  # Clear messages
    client.send_user("eve2", "0", "*", "Eve Again")
    time.sleep(0.1)

    msg = client.receive_message()
    print(f"Duplicate USER response: {msg}")

    assert client.has_reply_code("462"), f"Expected 462 (ERR_ALREADYREGISTRED) in messages: {client.messages}"

    client.socket.close()


def test_missing_user_parameters(irc_server):
    """Test that server rejects incomplete USER with ERR_NEEDMOREPARAMS (461)."""
    client = IRCClient("frank")
    client.connect("localhost", irc_server)
    client.socket.settimeout(2.0)

    # Send NICK first
    client.send_nick("frank")
    time.sleep(0.05)

    # Send incomplete USER command (missing parameters)
    client.send_raw("USER frank")
    time.sleep(0.1)

    msg = client.receive_message()
    print(f"Incomplete USER response: {msg}")

    assert client.has_reply_code("461"), f"Expected 461 (ERR_NEEDMOREPARAMS) in messages: {client.messages}"

    client.socket.close()


def test_server_registration_user_then_nick(irc_server):
    """Test successful registration with USER then NICK."""
    client = IRCClient("bob")
    client.connect("localhost", irc_server)

    # Send USER first
    client.send_user("bob", "0", "*", "Bob Jones")
    time.sleep(0.1)

    # Send NICK second
    client.send_nick("bob")
    time.sleep(0.1)

    # Read welcome sequence
    for i in range(4):
        msg = client.receive_message()
        print(f"Message {i+1}: {msg}")

    # Check for welcome replies
    assert client.has_reply_code("001"), f"Expected 001 in messages: {client.messages}"
    assert client.has_reply_code("002"), f"Expected 002 in messages: {client.messages}"
    assert client.has_reply_code("003"), f"Expected 003 in messages: {client.messages}"
    assert client.has_reply_code("004"), f"Expected 004 in messages: {client.messages}"

    client.socket.close()
