"""WebSocket endpoint for streaming live ExaPlay status events."""

from __future__ import annotations

import logging
from typing import Set

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status

from ..deps import api_key_auth, get_settings


logger = logging.getLogger(__name__)


router = APIRouter()

# Maintain a set of connected WebSocket clients.  Access to this
# collection should be performed atomically via the event loop.
connected_clients: Set[WebSocket] = set()


async def broadcast_event(event: dict) -> None:
    """Broadcast a status event to all connected WebSocket clients.

    Any clients that cannot be written to (for example because the
    connection has been closed) will be removed from the set.
    """
    # Copy to avoid modification during iteration
    for websocket in list(connected_clients):
        try:
            await websocket.send_json(event)
        except Exception:
            try:
                await websocket.close()
            finally:
                connected_clients.discard(websocket)


@router.websocket("/ws/status")
async def websocket_status(
    websocket: WebSocket,
    settings=Depends(get_settings),
) -> None:
    """Upgrade a connection to a WebSocket and stream OSC events.

    The client must supply a valid API key in the ``Authorization``
    header when establishing the connection.  If OSC support is
    disabled the connection will be closed with status 503.
    """
    # Enforce API key via dependency injection on header
    # FastAPI does not directly support injecting dependencies into
    # WebSocket routes, so we perform manual authentication here.
    headers = dict(websocket.headers)
    auth_header = headers.get("authorization") or headers.get("Authorization")
    if auth_header:
        try:
            scheme, token = auth_header.split(" ", 1)
        except ValueError:
            scheme, token = "", ""
    else:
        scheme, token = "", ""
    if not token or token != settings.api_key:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    if not settings.exaplay_osc_enable:
        await websocket.close(code=status.WS_1013_TRY_AGAIN_LATER)
        return
    await websocket.accept()
    connected_clients.add(websocket)
    try:
        # Keep the WebSocket open; incoming messages are ignored.
        while True:
            try:
                await websocket.receive_text()
            except WebSocketDisconnect:
                break
    finally:
        connected_clients.discard(websocket)