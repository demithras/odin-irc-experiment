"""Tests for client state machine."""
import asyncio
from unittest.mock import MagicMock

from irc_server.client import Client, RegistrationState


def _make_client():
    reader = MagicMock(spec=asyncio.StreamReader)
    writer = MagicMock(spec=asyncio.StreamWriter)
    writer.write = MagicMock()
    return Client(reader, writer)


def test_initial_state():
    c = _make_client()
    assert c.registration == RegistrationState.UNREGISTERED
    assert not c.is_registered
    assert c.nickname == ""
    assert c.username == ""


def test_set_nickname_unregistered_to_have_nick():
    c = _make_client()
    c.set_nickname("alice")
    assert c.nickname == "alice"
    assert c.registration == RegistrationState.HAVE_NICK


def test_set_userinfo_unregistered_to_have_user():
    c = _make_client()
    c.set_userinfo("alice", "Alice Smith")
    assert c.username == "alice"
    assert c.realname == "Alice Smith"
    assert c.registration == RegistrationState.HAVE_USER


def test_nick_then_user_completes_registration():
    c = _make_client()
    c.set_nickname("alice")
    c.set_userinfo("alice", "Alice")
    assert c.is_registered


def test_user_then_nick_completes_registration():
    c = _make_client()
    c.set_userinfo("alice", "Alice")
    c.set_nickname("alice")
    assert c.is_registered


def test_join_and_leave_channel():
    c = _make_client()
    c.join_channel("#test")
    assert "#test" in c.channels
    c.leave_channel("#test")
    assert "#test" not in c.channels


def test_leave_nonexistent_channel():
    c = _make_client()
    c.leave_channel("#nope")  # Should not raise
    assert "#nope" not in c.channels


def test_prefix():
    c = _make_client()
    c.set_nickname("alice")
    assert c.prefix == "alice!alice@localhost"


def test_set_nickname_idempotent_when_registered():
    c = _make_client()
    c.set_nickname("alice")
    c.set_userinfo("alice", "Alice")
    assert c.is_registered
    c.set_nickname("bob")
    assert c.nickname == "bob"
    assert c.is_registered  # stays registered


def test_set_userinfo_idempotent_when_have_user():
    c = _make_client()
    c.set_userinfo("alice", "Alice")
    assert c.registration == RegistrationState.HAVE_USER
    c.set_userinfo("bob", "Bob")
    assert c.registration == RegistrationState.HAVE_USER
