"""IRC channel membership management."""
from __future__ import annotations

from typing import TYPE_CHECKING

import icontract

if TYPE_CHECKING:
    from .client import Client


class Channel:
    """Represents an IRC channel with its member set."""

    def __init__(self, name: str) -> None:
        self.name = name
        self.members: set[Client] = set()

    @icontract.ensure(
        lambda self, client: client in self.members,
        "Client must be in members after add.",
    )
    def add_member(self, client: Client) -> None:
        """Add a client to the channel."""
        self.members.add(client)

    @icontract.ensure(
        lambda self, client: client not in self.members,
        "Client must not be in members after remove.",
    )
    def remove_member(self, client: Client) -> bool:
        """Remove a client from the channel.

        Returns True if the channel is now empty (should be destroyed).
        """
        self.members.discard(client)
        return len(self.members) == 0

    def is_member(self, client: Client) -> bool:
        """Check if a client is in the channel."""
        return client in self.members
