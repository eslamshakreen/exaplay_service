"""Tests for administrative endpoints."""

import pytest

from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_endpoint(async_client: AsyncClient) -> None:
    resp = await async_client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_version_endpoint(mock_server, async_client: AsyncClient) -> None:
    mock_server.responses = {
        "get:ver": "2.21.0.0",
    }
    resp = await async_client.get("/version", headers={"Authorization": "Bearer test-token"})
    assert resp.status_code == 200
    assert resp.json() == {"exaplayVersion": "2.21.0.0"}


@pytest.mark.asyncio
async def test_raw_command_endpoint(mock_server, async_client: AsyncClient) -> None:
    mock_server.responses = {
        "play,custom": "OK",
    }
    # send an arbitrary command via the admin endpoint
    resp = await async_client.post(
        "/exaplay/command",
        headers={"Authorization": "Bearer test-token"},
        json={"raw": "play,custom"},
    )
    assert resp.status_code == 200
    assert resp.json() == {"reply": "OK"}


@pytest.mark.asyncio
async def test_raw_command_validation(async_client: AsyncClient) -> None:
    resp = await async_client.post(
        "/exaplay/command",
        headers={"Authorization": "Bearer test-token"},
        json={"raw": ""},
    )
    assert resp.status_code == 400