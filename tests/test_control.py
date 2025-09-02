"""Integration tests for the playback control endpoints."""

import pytest

from httpx import AsyncClient


@pytest.mark.asyncio
async def test_play_and_stop(mock_server, async_client: AsyncClient) -> None:
    # Arrange expected replies
    mock_server.responses = {
        "play,showA": "OK",
        "stop,showA": "OK",
    }
    # Act
    resp_play = await async_client.post(
        "/compositions/showA/play", headers={"Authorization": "Bearer test-token"}
    )
    resp_stop = await async_client.post(
        "/compositions/showA/stop", headers={"Authorization": "Bearer test-token"}
    )
    # Assert
    assert resp_play.status_code == 200
    assert resp_play.json() == {"status": "ok"}
    assert resp_stop.status_code == 200
    assert resp_stop.json() == {"status": "ok"}


@pytest.mark.asyncio
async def test_cue_and_status(mock_server, async_client: AsyncClient) -> None:
    mock_server.responses = {
        "set:cue,showA,2": "OK",
        "get:status,showA": "1,15.6,939,2,300.0",
    }
    # Set cue
    resp_cue = await async_client.post(
        "/compositions/showA/cue",
        headers={"Authorization": "Bearer test-token"},
        json={"index": 2},
    )
    assert resp_cue.status_code == 200
    # Get status
    resp_status = await async_client.get(
        "/compositions/showA/status", headers={"Authorization": "Bearer test-token"}
    )
    assert resp_status.status_code == 200
    data = resp_status.json()
    assert data["state"] == "playing"
    assert data["clipIndex"] == 2
    assert pytest.approx(data["time"], rel=1e-3) == 15.6


@pytest.mark.asyncio
async def test_volume_round_trip(mock_server, async_client: AsyncClient) -> None:
    mock_server.responses = {
        "set:vol,showA,60": "OK",
        "get:vol,showA": "60",
    }
    resp_set = await async_client.post(
        "/compositions/showA/volume",
        headers={"Authorization": "Bearer test-token"},
        json={"value": 60},
    )
    assert resp_set.status_code == 200
    resp_get = await async_client.get(
        "/compositions/showA/volume", headers={"Authorization": "Bearer test-token"}
    )
    assert resp_get.status_code == 200
    assert resp_get.json() == {"value": 60}


@pytest.mark.asyncio
async def test_invalid_command_response(mock_server, async_client: AsyncClient) -> None:
    mock_server.responses = {
        "play,bad": "ERR",
    }
    resp = await async_client.post(
        "/compositions/bad/play", headers={"Authorization": "Bearer test-token"}
    )
    assert resp.status_code == 422
    assert resp.json()["error"] == "ERR from ExaPlay"


@pytest.mark.asyncio
async def test_authentication_required(async_client: AsyncClient) -> None:
    # Endpoints except healthz require authentication
    resp_no_auth = await async_client.get("/compositions/showA/status")
    assert resp_no_auth.status_code == 401
    resp_wrong_auth = await async_client.get(
        "/compositions/showA/status", headers={"Authorization": "Bearer wrong"}
    )
    assert resp_wrong_auth.status_code == 401