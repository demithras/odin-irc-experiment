"""Asyncio TCP IRC server.

Single-threaded event loop — no locks needed. All handler code runs
cooperatively via async/await, eliminating the race conditions that
plagued the threaded Odin implementation.
"""
from __future__ import annotations

import asyncio
import logging

import icontract

from .channel import Channel
from .client import Client
from .handlers import dispatch_command, handle_client_disconnect
from .message import Message, format_message, parse

logger = logging.getLogger(__name__)


class IRCServer:
    """Asyncio-based IRC server."""

    def __init__(self, host: str = "0.0.0.0", port: int = 6667) -> None:
        self.host = host
        self.port = port
        self.clients: dict[asyncio.StreamWriter, Client] = {}
        self.nicknames: dict[str, Client] = {}
        self.channels: dict[str, Channel] = {}
        self._server: asyncio.Server | None = None

    @icontract.ensure(
        lambda self, client, nickname, result: not result or nickname in self.nicknames,
        "If register returns True, nickname must be in dict.",
    )
    def register_nickname(self, client: Client, nickname: str) -> bool:
        """Attempt to register a nickname. Returns False if taken."""
        if nickname in self.nicknames:
            return False
        self.nicknames[nickname] = client
        return True

    def unregister_client(self, client: Client) -> None:
        """Remove client from server state (nicknames, clients map)."""
        # Remove from clients map
        if client.writer in self.clients:
            del self.clients[client.writer]

        # Remove from nicknames
        if client.nickname and client.nickname in self.nicknames:
            del self.nicknames[client.nickname]

    def broadcast_to_channel(
        self, channel_name: str, message: str, exclude: Client | None = None
    ) -> None:
        """Send a message to all members of a channel."""
        channel = self.channels.get(channel_name)
        if channel is None:
            return

        for member in channel.members:
            if exclude is not None and member is exclude:
                continue
            member.send(message)

    def broadcast_quit(self, client: Client, reason: str) -> None:
        """Broadcast QUIT to all unique peers across all shared channels."""
        unique_peers: set[Client] = set()

        for channel_name in client.channels:
            channel = self.channels.get(channel_name)
            if channel is None:
                continue
            for member in channel.members:
                if member is not client:
                    unique_peers.add(member)

        quit_msg = Message(
            prefix=client.prefix,
            command="QUIT",
            trailing=reason,
        )
        formatted = format_message(quit_msg)

        for peer in unique_peers:
            peer.send(formatted)

    def remove_client_from_channels(self, client: Client) -> list[str]:
        """Remove client from all channels, destroying empty ones."""
        channel_names = list(client.channels)

        for channel_name in channel_names:
            channel = self.channels.get(channel_name)
            if channel is None:
                continue
            channel_empty = channel.remove_member(client)
            if channel_empty:
                del self.channels[channel_name]

        client.channels.clear()
        return channel_names

    async def handle_client(
        self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        """Handle a single client connection."""
        client = Client(reader, writer)
        self.clients[writer] = client

        peername = writer.get_extra_info("peername")
        logger.info("Client connected from %s", peername)

        try:
            while True:
                try:
                    data = await reader.readline()
                except (ConnectionError, OSError):
                    break

                if not data:
                    break

                line = data.decode("utf-8", errors="replace")
                msg = parse(line)
                if msg is None:
                    continue

                should_close = dispatch_command(self, client, msg)
                # Drain write buffer after each command
                try:
                    await writer.drain()
                except (ConnectionError, OSError):
                    break

                if should_close:
                    break
        except Exception:
            logger.exception("Error handling client %s", peername)
        finally:
            # If QUIT wasn't sent, handle abnormal disconnect
            if client.channels:
                handle_client_disconnect(self, client)

            self.unregister_client(client)

            try:
                writer.close()
                await writer.wait_closed()
            except (ConnectionError, OSError):
                pass

            logger.info("Client disconnected: %s", peername)

    async def start(self) -> None:
        """Start the IRC server."""
        self._server = await asyncio.start_server(
            self.handle_client, self.host, self.port
        )
        addrs = ", ".join(str(s.getsockname()) for s in self._server.sockets)
        logger.info("IRC server listening on %s", addrs)
        print(f"Server listening on {self.host}:{self.port}")

        async with self._server:
            await self._server.serve_forever()

    def stop(self) -> None:
        """Stop the server."""
        if self._server is not None:
            self._server.close()
