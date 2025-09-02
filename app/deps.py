"""Dependency injection utilities for the ExaPlay API.

This module wires common dependencies for FastAPI endpoints.  It
exposes helpers to obtain the application settings, authenticate
requests via a bearer token, and retrieve the configured TCP client
from the application state.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .settings import Settings


def get_settings(request: Request) -> Settings:
    """Return the application settings stored in the ASGI application state.

    Parameters
    ----------
    request: Request
        The current request, used to access the underlying FastAPI app.

    Returns
    -------
    Settings
        The settings instance attached to `app.state` during startup.
    """
    return request.app.state.settings


security_scheme = HTTPBearer(auto_error=False)


async def api_key_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(security_scheme),
    settings: Settings = Depends(get_settings),
) -> None:
    """Authenticate requests using a static API key passed via a Bearer token.

    All routes except `/healthz` depend on this function.  If the
    provided token does not match the configured API key an
    ``HTTPException`` with status code 401 is raised.

    Parameters
    ----------
    credentials: HTTPAuthorizationCredentials | None
        Parsed credentials extracted by the :class:`HTTPBearer` security
        scheme.  If no credentials are supplied the request is
        unauthenticated.
    settings: Settings
        Application settings containing the expected API key.

    Raises
    ------
    HTTPException
        If the request is missing the Authorization header or the
        provided token does not match the configured secret.
    """
    if credentials is None or not credentials.scheme or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing API key")
    token = credentials.credentials
    if token != settings.api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")


def get_tcp_client(request: Request):  # noqa: ANN001
    """Retrieve the ExaPlay TCP client from application state.

    The client is instantiated during application startup and stored
    under ``app.state.tcp_client``.  This helper exposes it as a
    dependency for route handlers.

    Parameters
    ----------
    request: Request
        The incoming request, used to access the underlying ASGI app.

    Returns
    -------
    ExaPlayTCPClient
        The configured TCP client used for communicating with ExaPlay.
    """
    return request.app.state.tcp_client