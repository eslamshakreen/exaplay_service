"""Configure structured JSON logging for the application.

The logging subsystem writes JSON objects to standard output.  Each
log record includes a UTC timestamp, log level, and the original
message.  Additional context such as a trace identifier, route
information or command is pulled from the log record's `extra`
attributes if present.
"""

from __future__ import annotations

import datetime
import json
import logging
import sys
from typing import Any, Dict


class JsonFormatter(logging.Formatter):
    """Format log records as JSON objects.

    The formatter extracts well known attributes from the record's
    dictionary and combines them into a single JSON object.  The
    resulting JSON is written without surrounding whitespace.
    """

    def format(self, record: logging.LogRecord) -> str:  # noqa: D401
        # Base structure with timestamp and level
        log_record: Dict[str, Any] = {
            "ts": datetime.datetime.utcnow().isoformat() + "Z",
            "level": record.levelname,
            "msg": record.getMessage(),
        }
        # Include optional structured fields if provided via `extra`
        for field in ("trace_id", "route", "command", "comp", "latency_ms", "status"):
            value = getattr(record, field, None)
            if value is not None:
                log_record[field] = value
        return json.dumps(log_record, ensure_ascii=False)


def configure_logging(settings: Any) -> None:
    """Configure the root logger to emit JSON.

    Called during application startup.  Existing handlers are
    replaced.  The logging level is derived from the provided
    settings object, which must expose a `log_level` attribute.

    Parameters
    ----------
    settings: Any
        An object containing configuration, typically an instance of
        :class:`app.settings.Settings`.
    """
    logger = logging.getLogger()
    # Clear any handlers that may have been configured by Uvicorn or other libs
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
    logger.setLevel(settings.log_level.upper())
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    logger.addHandler(handler)