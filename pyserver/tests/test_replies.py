"""Tests for IRC reply formatting."""
from irc_server.replies import format_reply, RPL_WELCOME, ERR_NONICKNAMEGIVEN, ERR_ERRONEUSNICKNAME


def test_format_reply_with_nickname():
    result = format_reply("alice", RPL_WELCOME, [], "Welcome")
    assert result == ":server 001 alice :Welcome\r\n"


def test_format_reply_no_nickname_uses_star():
    result = format_reply("", ERR_NONICKNAMEGIVEN, [], "No nickname given")
    assert result == ":server 431 * :No nickname given\r\n"


def test_format_reply_with_params():
    result = format_reply("bob", ERR_ERRONEUSNICKNAME, ["123invalid"], "Erroneous nickname")
    assert result == ":server 432 bob 123invalid :Erroneous nickname\r\n"


def test_format_reply_starts_with_colon():
    result = format_reply("x", 1, [], "test")
    assert result.startswith(":")


def test_format_reply_ends_with_crlf():
    result = format_reply("x", 1, [], "test")
    assert result.endswith("\r\n")


def test_format_reply_code_zero_padded():
    result = format_reply("x", 1, [], "test")
    assert ":server 001 x" in result

    result2 = format_reply("x", 42, [], "test")
    assert ":server 042 x" in result2
