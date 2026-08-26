"""Source layer — the swappable hardware boundary.

`get_source()` returns the active source chosen by config (TELEMETRY_SOURCE).
A single cached instance is shared app-wide so simulator state (SoC drift, the
virtual lap) is continuous across requests and the stream.
"""

from __future__ import annotations

from functools import lru_cache

from app.config import get_settings
from app.sources.base import TelemetrySource
from app.sources.fake import FakeSource
from app.sources.real import RealSource

__all__ = ["TelemetrySource", "FakeSource", "RealSource", "get_source"]


@lru_cache
def get_source() -> TelemetrySource:
    """Build the configured source once and reuse it."""
    kind = get_settings().telemetry_source.lower()
    if kind == "fake":
        return FakeSource()
    if kind == "real":
        return RealSource()
    raise ValueError(f"Unknown TELEMETRY_SOURCE={kind!r}; expected 'fake' or 'real'.")
