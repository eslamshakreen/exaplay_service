"""Custom exceptions for ExaPlay protocol handling.

These exceptions are raised by the TCP client and higher level
functions when interacting with the ExaPlay server.  They map to
appropriate HTTP error statuses when caught by the API layer.
"""

class ExaPlayError(Exception):
    """Base class for all ExaPlay protocol errors."""


class GatewayTimeout(ExaPlayError):
    """Raised when a TCP connection attempt or read times out."""


class BadGateway(ExaPlayError):
    """Raised when there is a socket error communicating with ExaPlay."""


class ExaPlayCommandError(ExaPlayError):
    """Raised when ExaPlay returns an ``ERR`` response to a command."""

    def __init__(self, command: str) -> None:
        self.command = command
        super().__init__(f"ERR from ExaPlay for command {command}")