"""Playback control and composition‑specific endpoints."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Path, status

from ..deps import api_key_auth, get_settings, get_tcp_client
from ..exaplay.exceptions import BadGateway, ExaPlayCommandError, GatewayTimeout
from ..exaplay.mapper import parse_status, parse_volume
from ..exaplay.models import CueSetRequest, CuetimeSetRequest, StatusResponse, VolumeGetResponse, VolumeSetRequest


logger = logging.getLogger(__name__)


router = APIRouter(prefix="/compositions", tags=["compositions"], dependencies=[Depends(api_key_auth)])


@router.post("/{name}/play", status_code=status.HTTP_200_OK)
async def play_composition(
    name: str = Path(..., description="Name of the composition to play"),
    client=Depends(get_tcp_client),
) -> dict[str, Any]:
    """Start playback of a composition.

    Sends ``play,<name>`` to ExaPlay.  Returns HTTP 200 on success.
    """
    try:
        reply = await client.send_action(f"play,{name}")
    except GatewayTimeout:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="ExaPlay did not respond")
    except BadGateway:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Connection to ExaPlay failed")
    if reply == "ERR":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ERR from ExaPlay", "command": f"play,{name}"},
        )
    return {"status": "ok"}


@router.post("/{name}/pause", status_code=status.HTTP_200_OK)
async def pause_composition(
    name: str = Path(..., description="Name of the composition to pause"),
    client=Depends(get_tcp_client),
) -> dict[str, Any]:
    """Pause playback of a composition."""
    try:
        reply = await client.send_action(f"pause,{name}")
    except GatewayTimeout:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="ExaPlay did not respond")
    except BadGateway:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Connection to ExaPlay failed")
    if reply == "ERR":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ERR from ExaPlay", "command": f"pause,{name}"},
        )
    return {"status": "ok"}


@router.post("/{name}/stop", status_code=status.HTTP_200_OK)
async def stop_composition(
    name: str = Path(..., description="Name of the composition to stop"),
    client=Depends(get_tcp_client),
) -> dict[str, Any]:
    """Stop playback of a composition."""
    try:
        reply = await client.send_action(f"stop,{name}")
    except GatewayTimeout:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="ExaPlay did not respond")
    except BadGateway:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Connection to ExaPlay failed")
    if reply == "ERR":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ERR from ExaPlay", "command": f"stop,{name}"},
        )
    return {"status": "ok"}


@router.post("/{name}/cue", status_code=status.HTTP_200_OK)
async def set_cue(
    cue: CueSetRequest,
    name: str = Path(..., description="Name of the composition"),
    client=Depends(get_tcp_client),
) -> dict[str, Any]:
    """Jump to a cue index (timeline) or clip index (cuelist)."""
    try:
        reply = await client.send_action(f"set:cue,{name},{cue.index}")
    except GatewayTimeout:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="ExaPlay did not respond")
    except BadGateway:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Connection to ExaPlay failed")
    if reply == "ERR":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ERR from ExaPlay", "command": f"set:cue,{name},{cue.index}"},
        )
    return {"status": "ok"}


@router.post("/{name}/cuetime", status_code=status.HTTP_200_OK)
async def set_cuetime(
    body: CuetimeSetRequest,
    name: str = Path(..., description="Name of the composition"),
    client=Depends(get_tcp_client),
) -> dict[str, Any]:
    """Seek to a specific time in seconds on a timeline composition."""
    try:
        reply = await client.send_action(f"set:cuetime,{name},{body.seconds}")
    except GatewayTimeout:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="ExaPlay did not respond")
    except BadGateway:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Connection to ExaPlay failed")
    if reply == "ERR":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ERR from ExaPlay", "command": f"set:cuetime,{name},{body.seconds}"},
        )
    return {"status": "ok"}


@router.post("/{name}/volume", status_code=status.HTTP_200_OK)
async def set_volume(
    body: VolumeSetRequest,
    name: str = Path(..., description="Name of the composition"),
    client=Depends(get_tcp_client),
) -> dict[str, Any]:
    """Set the volume for a composition (0–100)."""
    try:
        reply = await client.send_action(f"set:vol,{name},{body.value}")
    except GatewayTimeout:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="ExaPlay did not respond")
    except BadGateway:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Connection to ExaPlay failed")
    if reply == "ERR":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ERR from ExaPlay", "command": f"set:vol,{name},{body.value}"},
        )
    return {"status": "ok"}


@router.get("/{name}/volume", response_model=VolumeGetResponse, status_code=status.HTTP_200_OK)
async def get_volume(
    name: str = Path(..., description="Name of the composition"),
    client=Depends(get_tcp_client),
) -> VolumeGetResponse:
    """Retrieve the current volume for a composition."""
    try:
        reply = await client.send_query(f"get:vol,{name}")
    except GatewayTimeout:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="ExaPlay did not respond")
    except BadGateway:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Connection to ExaPlay failed")
    if reply == "ERR":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ERR from ExaPlay", "command": f"get:vol,{name}"},
        )
    try:
        vol_int = parse_volume(reply)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Malformed volume response")
    return VolumeGetResponse(value=vol_int)


@router.get("/{name}/status", response_model=StatusResponse, status_code=status.HTTP_200_OK)
async def get_status(
    name: str = Path(..., description="Name of the composition"),
    client=Depends(get_tcp_client),
) -> StatusResponse:
    """Retrieve the current playback status of a composition."""
    try:
        reply = await client.send_query(f"get:status,{name}")
    except GatewayTimeout:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="ExaPlay did not respond")
    except BadGateway:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Connection to ExaPlay failed")
    if reply == "ERR":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ERR from ExaPlay", "command": f"get:status,{name}"},
        )
    try:
        status_obj = parse_status(reply)
    except ValueError:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Malformed status response")
    return status_obj