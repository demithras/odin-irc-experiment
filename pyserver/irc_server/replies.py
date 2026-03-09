"""IRC numeric reply formatting (RFC 1459)."""
import icontract

# IRC numeric reply codes
RPL_WELCOME = 1
RPL_YOURHOST = 2
RPL_CREATED = 3
RPL_MYINFO = 4
RPL_NAMREPLY = 353
RPL_ENDOFNAMES = 366

ERR_NOSUCHNICK = 401
ERR_NOSUCHCHANNEL = 403
ERR_CANNOTSENDTOCHAN = 404
ERR_NORECIPIENT = 411
ERR_NOTEXTTOSEND = 412
ERR_NONICKNAMEGIVEN = 431
ERR_ERRONEUSNICKNAME = 432
ERR_NICKNAMEINUSE = 433
ERR_NOTONCHANNEL = 442
ERR_NEEDMOREPARAMS = 461
ERR_ALREADYREGISTRED = 462


@icontract.require(lambda code: 1 <= code <= 999, "Code must be in 001-999 range.")
@icontract.ensure(lambda result: result.startswith(":"), "Reply must start with ':'.")
@icontract.ensure(lambda result: result.endswith("\r\n"), "Reply must end with CRLF.")
def format_reply(nickname: str, code: int, params: list[str], trailing: str) -> str:
    """Format a numeric reply into IRC protocol format.

    Returns string like ':server 001 nickname :Welcome message\\r\\n'
    """
    target = nickname if nickname else "*"
    parts = [f":server {code:03d} {target}"]
    for param in params:
        parts.append(param)
    result = " ".join(parts)
    return f"{result} :{trailing}\r\n"
