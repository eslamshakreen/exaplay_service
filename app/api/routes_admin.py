"""Administrative and miscellaneous endpoints."""

# app/api/routes_admin.py
from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from ..deps import api_key_auth, get_tcp_client
from ..exaplay.mapper import parse_version
from ..exaplay.exceptions import BadGateway, ExaPlayCommandError, GatewayTimeout

logger = logging.getLogger(__name__)
router = APIRouter()

class VersionResponse(BaseModel):
    exaplayVersion: str = Field(..., description="ExaPlay version string like 2.21.0.0")

@router.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}

@router.get("/version", response_model=VersionResponse, dependencies=[Depends(api_key_auth)])
async def version(client=Depends(get_tcp_client)) -> Any:
    """
    Query ExaPlay version. Prefer 'get:ver', fallback to 'ver'.
    """
    try:
        raw = await client.send("get:ver")
    except GatewayTimeout:
        # Fallback for builds that only support 'ver'
        try:
            raw = await client.send("ver")
        except GatewayTimeout as e:
            logger.error("version timeout on both get:ver and ver")
            raise HTTPException(status_code=504, detail="ExaPlay did not respond") from e
    except BadGateway as e:
        raise HTTPException(status_code=502, detail="TCP error") from e

    try:
        ver = parse_version(raw)
    except ValueError as e:
        logger.warning("Unexpected version reply: %r", raw)
        # still return the raw string to be helpful, but mark 200
        # or if تبي تشددها: ارفع 502. هنا رجعنا 200 مع parsed/regex.
        # نحافظ على 200 ونطبع regex أول 4 مقاطع:
        # لكن parse_version already regex-es; لو فشل، نرجّع raw as-is:
        ver = raw.strip()

    return {"exaplayVersion": ver}


class RawCommand(BaseModel):
    """Schema for issuing arbitrary commands to ExaPlay."""

    raw: str = Field(..., description="The raw command line to send, e.g. play,comp1")


@router.post("/exaplay/command", dependencies=[Depends(api_key_auth)])
async def send_raw_command(
    body: RawCommand,
    client=Depends(get_tcp_client),
) -> dict[str, Any]:
    """Pass a raw command through to ExaPlay.

    This endpoint is intended for administrative use.  It forwards
    arbitrary strings to the ExaPlay TCP interface.  The caller is
    responsible for ensuring the command is valid.  Note that this
    endpoint is **not** rate limited in this implementation; a real
    deployment should restrict its usage.
    """
    cmd = body.raw.strip()
    if not cmd:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Command must not be empty")
    try:
        reply = await client.send_command(cmd)
    except GatewayTimeout:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="ExaPlay did not respond")
    except BadGateway:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Connection to ExaPlay failed")
    if reply == "ERR":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": "ERR from ExaPlay", "command": cmd},
        )
    return {"reply": reply}