"""FastAPI application entry point.

This module constructs the FastAPI app, configures middleware and
logging, sets up the ExaPlay TCP client and optional OSC listener,
and includes the API routers.  The resulting ASGI application is
exposed as ``app`` for use by uvicorn or other ASGI servers.
"""

from __future__ import annotations

import time
import uuid
from typing import Callable

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from . import api
from .logging import configure_logging
from .settings import Settings
from .exaplay.tcp_client import ExaPlayTCPClient
from .exaplay.osc_listener import OSCListener


def create_app() -> FastAPI:
    """Instantiate and configure the FastAPI application."""
    settings = Settings()
    configure_logging(settings)
    app = FastAPI(
        title="ExaPlay API",
        version="0.1.0",
        openapi_url="/openapi.json",
        docs_url="/docs",
        redoc_url=None,
    )
    # Store settings in application state for dependency injection
    app.state.settings = settings
    # Instantiate the TCP client
    app.state.tcp_client = ExaPlayTCPClient(settings.exaplay_host, settings.exaplay_tcp_port)
    # Optionally create the OSC listener (broadcast callback wired at startup)
    if settings.exaplay_osc_enable:
        app.state.osc_listener = OSCListener(
            settings.exaplay_osc_prefix,
            settings.osc_listen_host,
            settings.osc_listen_port,
            broadcast=None,
        )
    # Add CORS middleware if necessary
    if settings.cors_allow_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_allow_origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    # Request/response logging and trace id middleware
    @app.middleware("http")
    async def trace_and_logging_middleware(request: Request, call_next: Callable[[Request], Response]) -> Response:
        start_time = time.perf_counter()
        trace_id = uuid.uuid4().hex
        request.state.trace_id = trace_id
        response: Response
        try:
            response = await call_next(request)
        finally:
            duration = (time.perf_counter() - start_time) * 1000
            # Attach the trace identifier to the response headers
            if hasattr(response, "headers"):
                response.headers["X-Trace-Id"] = trace_id
            # Structured log entry
            route = request.url.path
            import logging

            logger = logging.getLogger(__name__)
            logger.info(
                "request completed",
                extra={
                    "trace_id": trace_id,
                    "route": route,
                    "latency_ms": round(duration, 2),
                    "status": response.status_code if 'response' in locals() else 500,
                },
            )
        return response
    # Include routers
    app.include_router(api.routes_control.router)
    app.include_router(api.routes_admin.router)
    app.include_router(api.routes_events.router)
    # Application startup and shutdown
    @app.on_event("startup")
    async def on_startup() -> None:
        # Wire the OSC broadcast callback and start the listener
        if settings.exaplay_osc_enable:
            from .api.routes_events import broadcast_event

            app.state.osc_listener.broadcast = broadcast_event
            await app.state.osc_listener.start()

    @app.on_event("shutdown")
    async def on_shutdown() -> None:
        # Stop OSC listener if running
        if settings.exaplay_osc_enable:
            await app.state.osc_listener.stop()
    return app


app = create_app()