"""Pytest fixtures for the ExaPlay API tests."""

import asyncio
import os
from typing import Dict, Tuple

import pytest
import pytest_asyncio
from httpx import AsyncClient

from app.main import create_app


class MockExaPlayServer:
    """In‑process mock of the ExaPlay TCP server.

    The mock server listens for incoming TCP connections and responds
    with pre‑defined messages based on the exact command line it
    receives (without trailing CR).  Commands not present in the
    ``responses`` dictionary result in an ``OK`` reply.
    """

    def __init__(self, host: str, port: int) -> None:
        self.host = host
        self.port = port
        self.responses: Dict[str, str] = {}
        self._server: asyncio.AbstractServer | None = None

    async def handler(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            # Read until carriage return (\r)
            data = await reader.readuntil(b"\r")
        except Exception:
            writer.close()
            return
        # Decode the command without the terminator
        cmd = data.decode("utf-8", errors="ignore").rstrip("\r")
        # Look up a reply; default to OK
        reply = self.responses.get(cmd, "OK")
        writer.write(reply.encode("utf-8") + b"\r\n")
        await writer.drain()
        writer.close()

    async def start(self) -> None:
        self._server = await asyncio.start_server(self.handler, self.host, self.port)

    async def stop(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server = None


@pytest_asyncio.fixture
async def mock_server(unused_tcp_port: int) -> MockExaPlayServer:
    """Create and start a mock ExaPlay server on a free TCP port."""
    host = "127.0.0.1"
    port = unused_tcp_port
    server = MockExaPlayServer(host, port)
    await server.start()
    try:
        yield server
    finally:
        await server.stop()


@pytest_asyncio.fixture
async def async_client(mock_server: MockExaPlayServer) -> AsyncClient:
    """Yield an ``httpx.AsyncClient`` bound to the FastAPI app.

    The application is configured to communicate with the mock
    ExaPlay server by setting environment variables appropriately.
    OSC support is disabled for the tests to avoid binding UDP ports.
    """
    # Override environment variables for the duration of the test
    os.environ["EXAPLAY_HOST"] = mock_server.host
    os.environ["EXAPLAY_TCP_PORT"] = str(mock_server.port)
    os.environ["API_KEY"] = "test-token"
    os.environ["EXAPLAY_OSC_ENABLE"] = "false"
    # Create the FastAPI app after env variables are set
    app = create_app()
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client