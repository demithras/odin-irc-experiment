"""IRC nickname and channel name validation (RFC 2812)."""
import icontract

MAX_NICKNAME_LENGTH = 16

# RFC 2812: special = %x5B-60 / %x7B-7D ([ ] \ ` _ ^ { | })
_SPECIAL_CHARS = frozenset(chr(c) for c in range(0x5B, 0x61)) | frozenset(
    chr(c) for c in range(0x7B, 0x7E)
)


def _is_letter(c: str) -> bool:
    return ("A" <= c <= "Z") or ("a" <= c <= "z")


def _is_digit(c: str) -> bool:
    return "0" <= c <= "9"


def _is_special(c: str) -> bool:
    return c in _SPECIAL_CHARS


@icontract.ensure(
    lambda nickname, result: not result if nickname == "" else True,
    "Empty nickname is always invalid.",
)
@icontract.ensure(
    lambda nickname, result: not result if len(nickname) > MAX_NICKNAME_LENGTH else True,
    "Nickname exceeding max length is always invalid.",
)
def validate_nickname(nickname: str) -> bool:
    """Check if a nickname meets IRC requirements (RFC 2812 Section 2.3.1).

    Rules:
    - Not empty
    - Max 16 characters
    - First char: letter or special ([ ] \\ ` _ ^ { | })
    - Subsequent chars: letter, digit, special, or hyphen
    """
    if not nickname:
        return False

    if len(nickname) > MAX_NICKNAME_LENGTH:
        return False

    # First character must be letter or special
    if not _is_letter(nickname[0]) and not _is_special(nickname[0]):
        return False

    # Subsequent characters: letter, digit, special, or hyphen
    for c in nickname[1:]:
        if not _is_letter(c) and not _is_digit(c) and not _is_special(c) and c != "-":
            return False

    return True


def validate_user_params(params: list[str]) -> bool:
    """Check if USER command has enough parameters (at least 4)."""
    return len(params) >= 4


@icontract.ensure(
    lambda name, result: not result if name == "" else True,
    "Empty channel name is always invalid.",
)
@icontract.ensure(
    lambda name, result: not result if (name and name[0] != "#") else True,
    "Channel name without # prefix is always invalid.",
)
def validate_channel_name(name: str) -> bool:
    """Check if a channel name meets IRC requirements.

    Must start with '#'.
    """
    if not name:
        return False
    return name[0] == "#"
