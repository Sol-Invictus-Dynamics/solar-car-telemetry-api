"""Service liveness."""

from __future__ import annotations

from fastapi import APIRouter

from app.config import get_settings
from app.models import utc_now

router = APIRouter(tags=["health"])


@router.get(
    "/api/health",
    summary="Service liveness check",
    description="Returns ok plus which telemetry source is active. Use for uptime probes.",
)
def health() -> dict:
    return {
        "status": "ok",
        "source": get_settings().telemetry_source,
        "timestamp": utc_now().isoformat(),
    }
