"""Tests for the CSV parsing utilities in ``app.exaplay.mapper``."""

import pytest

from app.exaplay.mapper import parse_status


def test_parse_status_success() -> None:
    raw = "1,15.65,939,-1,300"
    result = parse_status(raw)
    assert result.state == "playing"
    assert result.time == 15.65
    assert result.frame == 939
    assert result.clipIndex == -1
    assert result.duration == 300.0


def test_parse_status_invalid_length() -> None:
    raw = "1,2,3"
    with pytest.raises(ValueError):
        parse_status(raw)