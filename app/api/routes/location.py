"""Location resource: latest reading + history."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import HistoryDep, SourceDep, StorageDep
from app.models import LocationReading

router = APIRouter(prefix="/api/location", tags=["location"])


@router.get(
    "",
    response_model=LocationReading,
    summary="Latest location reading",
    description="Current GPS latitude/longitude, altitude, ground speed and heading.",
)
def get_location(source: SourceDep) -> LocationReading:
    return source.read_location()


@router.get(
    "/history",
    summary="Location history",
    description="Past location fixes, newest first. Filter with from/to (ISO-8601 UTC) and limit.",
)
def location_history(params: HistoryDep, storage: StorageDep) -> list[dict]:
    return storage.history("location", from_ts=params.from_, to_ts=params.to, limit=params.limit)
