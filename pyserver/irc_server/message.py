"""IRC message parsing and formatting.

Translates between raw IRC protocol strings and structured Message objects.
Format: [':' prefix ' '] command [params] [' :' trailing] CR LF
"""
from __future__ import annotations

from dataclasses import dataclass, field

import icontract


@dataclass
class Message:
    """Parsed IRC message."""

    prefix: str = ""
    command: str = ""
    params: list[str] = field(default_factory=list)
    trailing: str = ""


@icontract.ensure(
    lambda result: result is None or result.command != "",
    "Parsed message must have a non-empty command.",
)
def parse(raw: str) -> Message | None:
    """Parse a raw IRC message string into a Message.

    Returns None if the message is empty or malformed.
    """
    line = raw.rstrip("\r\n")
    if not line:
        return None

    rest = line
    prefix = ""

    # Parse prefix (starts with ':')
    if rest.startswith(":"):
        parts = rest[1:].split(" ", 1)
        if len(parts) < 2:
            return None
        prefix = parts[0]
        rest = parts[1]

    # Parse trailing (after ' :')
    trailing = ""
    colon_idx = rest.find(" :")
    if colon_idx != -1:
        trailing = rest[colon_idx + 2 :]
        rest = rest[:colon_idx]

    # Split remaining into command and params
    tokens = rest.split(" ")
    tokens = [t for t in tokens if t]  # Remove empty tokens
    if not tokens:
        return None

    command = tokens[0]
    params = tokens[1:]

    return Message(prefix=prefix, command=command, params=params, trailing=trailing)


@icontract.require(lambda message: message.command != "", "Command must be non-empty.")
@icontract.ensure(lambda result: result.endswith("\r\n"), "Formatted message must end with CRLF.")
def format_message(message: Message) -> str:
    """Format a Message back into IRC protocol format."""
    parts: list[str] = []

    if message.prefix:
        parts.append(f":{message.prefix}")

    parts.append(message.command)

    for param in message.params:
        parts.append(param)

    result = " ".join(parts)

    if message.trailing:
        result += f" :{message.trailing}"

    return result + "\r\n"
