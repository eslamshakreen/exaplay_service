"""Pydantic models representing requests and responses.

These models define the contract between the HTTP API and its
consumers.  Request models perform basic validation on incoming
payloads, ensuring values such as cue indexes and volumes fall within
acceptable ranges.  Response models describe the normalized
representation of data returned by ExaPlay.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, conint, confloat


class VolumeSetRequest(BaseModel):
    """Model for setting a composition's volume."""

    value: conint(ge=0, le=100) = Field(
        ..., description="Volume level (0 to 100 inclusive)",
        examples=[50],
    )


class VolumeGetResponse(BaseModel):
    """Model for returning a composition's current volume."""

    value: int = Field(..., description="Current volume level")


class CueSetRequest(BaseModel):
    """Model for jumping to a cue/clip index."""

    index: conint(ge=1) = Field(
        ..., description="Cue index for timelines or clip index (1‑based) for cuelists",
        examples=[1],
    )


class CuetimeSetRequest(BaseModel):
    """Model for seeking to a specific time in seconds."""

    seconds: confloat(ge=0) = Field(
        ..., description="Position in seconds on the timeline",
        examples=[12.5],
    )


class StatusResponse(BaseModel):
    """Normalized playback status for a composition."""

    state: str = Field(..., description="Playback state: stopped, playing or paused")
    time: float = Field(..., description="Current time in seconds")
    frame: int = Field(..., description="Current frame number")
    clipIndex: int = Field(..., description="Current clip/cue index (-1 if none)")
    duration: float = Field(..., description="Total duration of the composition in seconds")