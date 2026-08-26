"""Battery resource: latest reading + history."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import HistoryDep, SourceDep, StorageDep
from app.models import BatteryReading

router = APIRouter(prefix="/api/battery", tags=["battery"])


@router.get(
    "",
    response_model=BatteryReading,
    summary="Latest battery reading",
    description="Current pack SoC, voltage, current (+charging/−discharging), temperature and health.",
)
def get_battery(source: SourceDep) -> BatteryReading:
    return source.read_battery()


@router.get(
    "/history",
    summary="Battery history",
    description="Past battery readings, newest first. Filter with from/to (ISO-8601 UTC) and limit.",
)
def battery_history(params: HistoryDep, storage: StorageDep) -> list[dict]:
    return storage.history("battery", from_ts=params.from_, to_ts=params.to, limit=params.limit)
