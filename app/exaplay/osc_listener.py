"""Asynchronous OSC listener for ExaPlay status messages.

ExaPlay can emit OSC bundles containing playback status updates for
each composition.  When enabled (see the EXAPLAY_OSC_ENABLE
configuration flag) this listener binds to the configured host and
port and listens for OSC messages under a configurable prefix.  The
received events are normalised and forwarded to a broadcast callback.

For example, if the prefix is ``exaplay`` and ExaPlay sends a bundle
to ``/exaplay/showA`` with three arguments (status, cuetime,
cueframe), the listener will construct an event dict:

```
{
  "composition": "showA",
  "status": 1,
  "cuetime": 15.6,
  "cueframe": 123
}
```

and pass it to the broadcast function.  Client code is responsible
for delivering these events to connected WebSocket clients.
"""

from __future__ import annotations

import asyncio
from typing import Awaitable, Callable, Optional

from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import AsyncIOOSCUDPServer


class OSCListener:
    """Listen for OSC status bundles from ExaPlay.

    Parameters
    ----------
    prefix: str
        The OSC address prefix configured in ExaPlay (default
        ``exaplay``).  Messages with addresses not beginning with
        ``/{prefix}/`` are ignored.
    host: str
        The hostname or IP address on which to bind the listener.
    port: int
        The UDP port on which to bind the listener.
    broadcast: Callable[[dict], Awaitable[None]] | None
        A coroutine function that is called for each parsed status
        event.  It is passed a dict containing the composition name
        and the status payload.  The broadcast function is assigned
        at runtime by the application once the WebSocket endpoint has
        been created.
    """

    def __init__(self, prefix: str, host: str, port: int, broadcast: Optional[Callable[[dict], Awaitable[None]]]) -> None:
        self.prefix = prefix
        self.host = host
        self.port = port
        self.broadcast: Optional[Callable[[dict], Awaitable[None]]] = broadcast
        self._server: Optional[AsyncIOOSCUDPServer] = None
        self._transport: Optional[asyncio.DatagramTransport] = None
        # Set up a dispatcher that calls our default handler for all messages
        self.dispatcher = Dispatcher()
        self.dispatcher.set_default_handler(self._handle_any)

    async def _handle_any(self, address: str, *args: list) -> None:
        """Handle any OSC message and forward status bundles.

        The address is expected to be of the form
        ``/{prefix}/{composition}``.  If at least three positional
        arguments are present they are interpreted as
        ``(status:int, cuetime:float, cueframe:int)``.  Invalid
        payloads are ignored silently.
        """
        # Ensure the address matches our prefix
        # address begins with '/' per python-osc semantics
        parts = address.lstrip("/").split("/")
        if len(parts) < 2:
            return
        if parts[0] != self.prefix:
            return
        composition = parts[1]
        if len(args) < 3:
            # Not a status bundle we recognise
            return
        try:
            status = int(args[0])
            cuetime = float(args[1])
            cueframe = int(args[2])
        except Exception:
            return
        event = {
            "composition": composition,
            "status": status,
            "cuetime": cuetime,
            "cueframe": cueframe,
        }
        # Broadcast the event if a callback has been registered
        if self.broadcast is not None:
            try:
                await self.broadcast(event)
            except Exception:
                # Suppress exceptions from broadcasting so that the
                # listener continues to function.  Logging is handled
                # in the broadcast function.
                pass

    async def start(self) -> None:
        """Start the OSC UDP server and begin listening for messages."""
        if self._server is not None:
            return  # Already running
        loop = asyncio.get_running_loop()
        self._server = AsyncIOOSCUDPServer((self.host, self.port), self.dispatcher, loop)
        self._transport, _ = await self._server.create_serve_endpoint()

    async def stop(self) -> None:
        """Stop the OSC server and close its transport."""
        if self._transport is not None:
            self._transport.close()
            self._transport = None
        self._server = None