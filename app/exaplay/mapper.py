"""Convert raw ExaPlay CSV responses into structured Python objects.

The ExaPlay TCP protocol returns comma‑separated values for status
queries and other getters.  This module centralises the logic for
parsing these strings into strongly typed data structures defined in
``app.exaplay.models``.  Parsing functions raise ``ValueError`` if
the reply does not conform to the expected schema.
"""

from __future__ import annotations

from typing import List
import re

from .models import StatusResponse


STATE_MAPPING = {
    0: "stopped",
    1: "playing",
    2: "paused",
}


def parse_status(raw: str) -> StatusResponse:
    """Parse a ``get:status`` reply into a :class:`StatusResponse`.

    The raw reply is expected to be a comma separated list of five
    values: ``state``, ``time``, ``frame``, ``clipIndex`` and
    ``duration``.  The state field is an integer (0 = stop,
    1 = playing, 2 = pause).  Time and duration are floats, frame and
    clipIndex are integers.  The ``clipIndex`` may be ``-1`` when no
    clip is active.

    Parameters
    ----------
    raw: str
        The CSV string returned by ExaPlay (without any terminators).

    Returns
    -------
    StatusResponse
        The parsed status response.

    Raises
    ------
    ValueError
        If the string does not contain exactly five values or they
        cannot be coerced into the expected types.
    """
    parts: List[str] = [p.strip() for p in raw.split(",")]
    if len(parts) != 5:
        raise ValueError(f"Expected 5 comma separated values, got {len(parts)}: {raw}")
    try:
        state_int = int(parts[0])
        time_s = float(parts[1])
        frame = int(parts[2])
        clip_index = int(parts[3])
        duration_s = float(parts[4])
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Malformed status string: {raw}") from exc
    state_str = STATE_MAPPING.get(state_int)
    if state_str is None:
        raise ValueError(f"Unknown state value {state_int}")
    return StatusResponse(
        state=state_str,
        time=time_s,
        frame=frame,
        clipIndex=clip_index,
        duration=duration_s,
    )


def parse_volume(raw: str) -> int:
    """Parse a volume getter response into an integer (0–100).

    The ExaPlay ``get:vol`` command returns a single integer between
    0 and 100 inclusive.  This function strips any whitespace and
    converts the string to an integer.

    Parameters
    ----------
    raw: str
        The reply from ExaPlay for a ``get:vol`` command.

    Returns
    -------
    int
        The volume as an integer.

    Raises
    ------
    ValueError
        If the reply cannot be interpreted as an integer.
    """
    value = raw.strip()
    try:
        vol = int(value)
    except Exception as exc:  # noqa: BLE001
        raise ValueError(f"Invalid volume value: {raw}") from exc
    return vol


def parse_version(raw: str) -> str:
    """Extract and return the version string from the ExaPlay response.

    The version string can be in any format that includes four numeric parts.

    Parameters
    ----------
    raw: str
        The version string returned by ExaPlay.

    Returns
    -------
    str
        The extracted version string.

    Raises
    ------
    ValueError
        If the version string does not match the expected format.
    """
    # Extract first thing that looks like 4-part version
    m = re.search(r"\d+\.\d+\.\d+\.\d+", raw)
    if not m:
        raise ValueError(f"Unexpected version reply: {raw!r}")
    return m.group(0)