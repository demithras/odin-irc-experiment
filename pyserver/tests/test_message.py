"""Tests for message parsing and formatting."""
from irc_server.message import Message, format_message, parse


def test_parse_simple_command():
    msg = parse("NICK alice\r\n")
    assert msg is not None
    assert msg.command == "NICK"
    assert msg.params == ["alice"]
    assert msg.prefix == ""
    assert msg.trailing == ""


def test_parse_with_trailing():
    msg = parse("USER alice 0 * :Alice Smith\r\n")
    assert msg is not None
    assert msg.command == "USER"
    assert msg.params == ["alice", "0", "*"]
    assert msg.trailing == "Alice Smith"


def test_parse_with_prefix():
    msg = parse(":server 001 alice :Welcome\r\n")
    assert msg is not None
    assert msg.prefix == "server"
    assert msg.command == "001"
    assert msg.params == ["alice"]
    assert msg.trailing == "Welcome"


def test_parse_empty_returns_none():
    assert parse("") is None
    assert parse("\r\n") is None


def test_parse_prefix_only_returns_none():
    assert parse(":server\r\n") is None


def test_format_simple():
    msg = Message(command="NICK", params=["alice"])
    assert format_message(msg) == "NICK alice\r\n"


def test_format_with_trailing():
    msg = Message(command="PRIVMSG", params=["#test"], trailing="hello world")
    assert format_message(msg) == "PRIVMSG #test :hello world\r\n"


def test_format_with_prefix():
    msg = Message(prefix="alice!alice@localhost", command="JOIN", params=["#test"])
    assert format_message(msg) == ":alice!alice@localhost JOIN #test\r\n"


def test_format_ends_with_crlf():
    msg = Message(command="QUIT")
    result = format_message(msg)
    assert result.endswith("\r\n")


def test_roundtrip():
    original = Message(prefix="nick!user@host", command="PRIVMSG", params=["#chan"], trailing="hello")
    raw = format_message(original)
    parsed = parse(raw)
    assert parsed is not None
    assert parsed.prefix == original.prefix
    assert parsed.command == original.command
    assert parsed.params == original.params
    assert parsed.trailing == original.trailing
