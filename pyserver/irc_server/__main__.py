"""Entry point: python -m irc_server"""
import asyncio
import logging

from .server import IRCServer


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
    server = IRCServer("0.0.0.0", 6667)
    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
