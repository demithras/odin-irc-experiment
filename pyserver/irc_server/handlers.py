"""IRC command handlers and dispatch.

Eight handlers: NICK, USER, PING, PONG, PRIVMSG, JOIN, PART, QUIT.
dispatch_command routes messages to the appropriate handler.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import icontract

from . import replies
from .channel import Channel
from .message import Message, format_message
from .validation import validate_channel_name, validate_nickname

if TYPE_CHECKING:
    from .server import IRCServer


def handle_nick(server: IRCServer, client: "Client", message: Message) -> None:
    """Process NICK command: validate nickname format and uniqueness."""
    from .client import Client

    if not message.params or not message.params[0]:
        client.send(replies.format_reply(client.nickname, replies.ERR_NONICKNAMEGIVEN, [], "No nickname given"))
        return

    # NICK must have exactly 1 parameter (no spaces allowed)
    if len(message.params) > 1:
        client.send(replies.format_reply(client.nickname, replies.ERR_ERRONEUSNICKNAME, [message.params[0]], "Erroneous nickname"))
        return

    nickname = message.params[0]

    if not validate_nickname(nickname):
        client.send(replies.format_reply(client.nickname, replies.ERR_ERRONEUSNICKNAME, [nickname], "Erroneous nickname"))
        return

    if not server.register_nickname(client, nickname):
        client.send(replies.format_reply(client.nickname, replies.ERR_NICKNAMEINUSE, [nickname], "Nickname is already in use"))
        return

    client.set_nickname(nickname)

    if client.is_registered:
        _send_welcome(server, client)


def handle_user(server: IRCServer, client: "Client", message: Message) -> None:
    """Process USER command: set username/realname, complete registration."""
    if client.is_registered:
        client.send(replies.format_reply(client.nickname, replies.ERR_ALREADYREGISTRED, [], "You may not reregister"))
        return

    # USER <username> <mode> <unused> :<realname>
    # Need at least 3 params + trailing
    if len(message.params) < 3 or not message.trailing:
        client.send(replies.format_reply(client.nickname, replies.ERR_NEEDMOREPARAMS, ["USER"], "Not enough parameters"))
        return

    username = message.params[0]
    realname = message.trailing

    client.set_userinfo(username, realname)

    if client.is_registered:
        _send_welcome(server, client)


def handle_ping(server: IRCServer, client: "Client", message: Message) -> None:
    """Process PING command: respond with PONG echoing the token."""
    token = message.params[0] if message.params else ""

    pong = Message(command="PONG", params=["localhost"])
    if token:
        pong.trailing = token

    client.send(format_message(pong))


def handle_pong(server: IRCServer, client: "Client", message: Message) -> None:
    """Process PONG command: no-op in MVP."""


def handle_privmsg(server: IRCServer, client: "Client", message: Message) -> None:
    """Process PRIVMSG command: route to channel or user."""
    if not message.params:
        client.send(replies.format_reply(client.nickname, replies.ERR_NORECIPIENT, [], "No recipient given (PRIVMSG)"))
        return

    has_text = bool(message.trailing) or len(message.params) >= 2
    if not has_text:
        client.send(replies.format_reply(client.nickname, replies.ERR_NOTEXTTOSEND, [], "No text to send"))
        return

    target = message.params[0]
    text = message.trailing if message.trailing else message.params[1]

    privmsg = Message(
        prefix=client.prefix,
        command="PRIVMSG",
        params=[target],
        trailing=text,
    )
    formatted = format_message(privmsg)

    if target.startswith("#"):
        # Channel message
        channel = server.channels.get(target)
        if channel is None:
            client.send(replies.format_reply(client.nickname, replies.ERR_NOSUCHCHANNEL, [target], "No such channel"))
            return

        if not channel.is_member(client):
            client.send(replies.format_reply(client.nickname, replies.ERR_CANNOTSENDTOCHAN, [target], "Cannot send to channel"))
            return

        server.broadcast_to_channel(target, formatted, exclude=client)
    else:
        # Direct message
        target_client = server.nicknames.get(target)
        if target_client is None:
            client.send(replies.format_reply(client.nickname, replies.ERR_NOSUCHNICK, [target], "No such nick/channel"))
            return

        target_client.send(formatted)


def handle_join(server: IRCServer, client: "Client", message: Message) -> None:
    """Process JOIN command: create/join channel, send NAMES list."""
    if not message.params or not message.params[0]:
        client.send(replies.format_reply(client.nickname, replies.ERR_NEEDMOREPARAMS, ["JOIN"], "Not enough parameters"))
        return

    channel_name = message.params[0]

    if not validate_channel_name(channel_name):
        client.send(replies.format_reply(client.nickname, replies.ERR_NOSUCHCHANNEL, [channel_name], "No such channel"))
        return

    # Get or create channel
    channel = server.channels.get(channel_name)
    if channel is None:
        channel = Channel(channel_name)
        server.channels[channel_name] = channel

    channel.add_member(client)
    client.join_channel(channel_name)

    # JOIN echo to all channel members (including joiner)
    join_msg = Message(prefix=client.prefix, command="JOIN", params=[channel_name])
    join_echo = format_message(join_msg)
    server.broadcast_to_channel(channel_name, join_echo)

    # NAMES list to joiner
    _send_names(server, client, channel)


def handle_part(server: IRCServer, client: "Client", message: Message) -> None:
    """Process PART command: leave channel, destroy if empty."""
    if not message.params or not message.params[0]:
        client.send(replies.format_reply(client.nickname, replies.ERR_NEEDMOREPARAMS, ["PART"], "Not enough parameters"))
        return

    channel_name = message.params[0]

    channel = server.channels.get(channel_name)
    if channel is None:
        client.send(replies.format_reply(client.nickname, replies.ERR_NOSUCHCHANNEL, [channel_name], "No such channel"))
        return

    if not channel.is_member(client):
        client.send(replies.format_reply(client.nickname, replies.ERR_NOTONCHANNEL, [channel_name], "You're not on that channel"))
        return

    # PART echo to all members (including leaver)
    part_msg = Message(prefix=client.prefix, command="PART", params=[channel_name])
    if message.trailing:
        part_msg.trailing = message.trailing
    part_echo = format_message(part_msg)
    server.broadcast_to_channel(channel_name, part_echo)

    # Remove from channel
    client.leave_channel(channel_name)
    channel_empty = channel.remove_member(client)

    if channel_empty:
        del server.channels[channel_name]


@icontract.ensure(lambda result: result is True, "QUIT always signals connection close.")
def handle_quit(server: IRCServer, client: "Client", message: Message) -> bool:
    """Process QUIT command: notify peers, clean up channels.

    Returns True to signal connection should close.
    """
    reason = message.trailing if message.trailing else "Client Quit"

    # Send ERROR to quitting client
    client.send(f"ERROR :Closing Link: localhost ({reason})\r\n")

    # Broadcast QUIT to peers BEFORE removing from channels
    server.broadcast_quit(client, reason)

    # Remove from all channels
    server.remove_client_from_channels(client)

    return True


def handle_client_disconnect(server: IRCServer, client: "Client") -> None:
    """Handle abnormal TCP disconnection (no ERROR sent)."""
    server.broadcast_quit(client, "Connection closed")
    server.remove_client_from_channels(client)


@icontract.ensure(
    lambda result: isinstance(result, bool),
    "dispatch_command must return a bool.",
)
def dispatch_command(server: IRCServer, client: "Client", message: Message) -> bool:
    """Route an IRC message to the appropriate handler.

    Returns True if the connection should be closed (QUIT).
    """
    handlers = {
        "NICK": handle_nick,
        "USER": handle_user,
        "PING": handle_ping,
        "PONG": handle_pong,
        "PRIVMSG": handle_privmsg,
        "JOIN": handle_join,
        "PART": handle_part,
    }

    if message.command == "QUIT":
        return handle_quit(server, client, message)

    handler = handlers.get(message.command)
    if handler is not None:
        handler(server, client, message)

    return False


# ─── Private helpers ───

def _send_welcome(server: IRCServer, client: "Client") -> None:
    """Send welcome sequence (001-004) to newly registered client."""
    client.send(replies.format_reply(client.nickname, replies.RPL_WELCOME, [], "Welcome"))
    client.send(replies.format_reply(client.nickname, replies.RPL_YOURHOST, [], "Your host"))
    client.send(replies.format_reply(client.nickname, replies.RPL_CREATED, [], "Created"))
    client.send(replies.format_reply(client.nickname, replies.RPL_MYINFO, [], "Server info"))


def _send_names(server: IRCServer, client: "Client", channel: Channel) -> None:
    """Send RPL_NAMREPLY + RPL_ENDOFNAMES to a client."""
    # Collect and sort nicknames for deterministic output
    nicknames = sorted(m.nickname for m in channel.members)
    names_list = " ".join(nicknames)

    client.send(replies.format_reply(
        client.nickname, replies.RPL_NAMREPLY, ["=", channel.name], names_list
    ))
    client.send(replies.format_reply(
        client.nickname, replies.RPL_ENDOFNAMES, [channel.name], "End of /NAMES list"
    ))
