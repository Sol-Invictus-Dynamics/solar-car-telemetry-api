"""Solar array resource: latest reading + history."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import HistoryDep, SourceDep, StorageDep
from app.models import SolarReading

router = APIRouter(prefix="/api/solar", tags=["solar"])


@router.get(
    "",
    response_model=SolarReading,
    summary="Latest solar reading",
    description="Current array output power, voltage, current, panel temperature and efficiency.",
)
def get_solar(source: SourceDep) -> SolarReading:
    return source.read_solar()


@router.get(
    "/history",
    summary="Solar history",
    description="Past solar readings, newest first. Filter with from/to (ISO-8601 UTC) and limit.",
)
def solar_history(params: HistoryDep, storage: StorageDep) -> list[dict]:
    return storage.history("solar", from_ts=params.from_, to_ts=params.to, limit=params.limit)
