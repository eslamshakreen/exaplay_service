"""API package exposing the HTTP and WebSocket routes.

Each submodule defines a logical group of endpoints.  Importing this
module does not perform any side effects; routers are defined on
module import time and can be included into a FastAPI app via
``include_router``.
"""

from . import routes_admin, routes_control, routes_events  # noqa: F401