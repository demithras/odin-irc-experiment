"""Tests for channel membership."""
from unittest.mock import MagicMock

from irc_server.channel import Channel


def _mock_client(name):
    c = MagicMock()
    c.nickname = name
    return c


def test_create_channel():
    ch = Channel("#test")
    assert ch.name == "#test"
    assert len(ch.members) == 0


def test_add_member():
    ch = Channel("#test")
    c = _mock_client("alice")
    ch.add_member(c)
    assert c in ch.members
    assert ch.is_member(c)


def test_remove_member_not_empty():
    ch = Channel("#test")
    c1 = _mock_client("alice")
    c2 = _mock_client("bob")
    ch.add_member(c1)
    ch.add_member(c2)
    empty = ch.remove_member(c1)
    assert not empty
    assert not ch.is_member(c1)
    assert ch.is_member(c2)


def test_remove_member_returns_true_when_empty():
    ch = Channel("#test")
    c = _mock_client("alice")
    ch.add_member(c)
    empty = ch.remove_member(c)
    assert empty
    assert len(ch.members) == 0


def test_is_member_false_before_add():
    ch = Channel("#test")
    c = _mock_client("alice")
    assert not ch.is_member(c)


def test_remove_nonmember():
    ch = Channel("#test")
    c = _mock_client("ghost")
    empty = ch.remove_member(c)
    assert empty  # Already empty
