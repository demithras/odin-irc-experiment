"""IRC client state machine.

Tracks registration state, nickname, username, and channel membership.
Four states: UNREGISTERED → HAVE_NICK / HAVE_USER → REGISTERED.
"""
from __future__ import annotations

import asyncio
import enum

import icontract


class RegistrationState(enum.Enum):
    UNREGISTERED = "unregistered"
    HAVE_NICK = "have_nick"
    HAVE_USER = "have_user"
    REGISTERED = "registered"


class Client:
    """Represents a connected IRC client."""

    @icontract.ensure(
        lambda self: self.registration == RegistrationState.UNREGISTERED,
        "New client starts unregistered.",
    )
    def __init__(
        self,
        reader: asyncio.StreamReader,
        writer: asyncio.StreamWriter,
        hostname: str = "localhost",
    ) -> None:
        self.reader = reader
        self.writer = writer
        self.hostname = hostname
        self.nickname = ""
        self.username = ""
        self.realname = ""
        self.registration = RegistrationState.UNREGISTERED
        self.channels: set[str] = set()

    @property
    def is_registered(self) -> bool:
        return self.registration == RegistrationState.REGISTERED

    @icontract.require(lambda nickname: nickname != "", "Nickname must be non-empty.")
    def set_nickname(self, nickname: str) -> None:
        """Set nickname and advance registration state."""
        self.nickname = nickname

        if self.registration == RegistrationState.UNREGISTERED:
            self.registration = RegistrationState.HAVE_NICK
        elif self.registration == RegistrationState.HAVE_USER:
            self.registration = RegistrationState.REGISTERED

    @icontract.require(lambda username: username != "", "Username must be non-empty.")
    def set_userinfo(self, username: str, realname: str) -> None:
        """Set username/realname and advance registration state."""
        self.username = username
        self.realname = realname

        if self.registration == RegistrationState.UNREGISTERED:
            self.registration = RegistrationState.HAVE_USER
        elif self.registration == RegistrationState.HAVE_NICK:
            self.registration = RegistrationState.REGISTERED

    @icontract.ensure(
        lambda self, channel: channel in self.channels,
        "Channel must be in client's set after join.",
    )
    def join_channel(self, channel: str) -> None:
        """Track that this client joined a channel."""
        self.channels.add(channel)

    def leave_channel(self, channel: str) -> None:
        """Track that this client left a channel."""
        self.channels.discard(channel)

    def send(self, data: str) -> None:
        """Send raw string to the client's TCP connection."""
        try:
            self.writer.write(data.encode("utf-8"))
        except (ConnectionError, OSError):
            pass

    @property
    def prefix(self) -> str:
        """Return nick!nick@localhost prefix string."""
        return f"{self.nickname}!{self.nickname}@localhost"
