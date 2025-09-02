"""Application package for the ExaPlay API.

This package exposes the `app` object used by uvicorn to run the
service.  All configuration and dependency wiring happens in
`main.py`.  The subpackages under `exaplay` implement the protocol
translation layer while `api` contains the HTTP routes.
"""

from .main import app  # noqa: F401  - exported for ASGI servers