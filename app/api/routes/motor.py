"""Motor resource: latest reading + history."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import HistoryDep, SourceDep, StorageDep
from app.models import MotorReading

router = APIRouter(prefix="/api/motor", tags=["motor"])


@router.get(
    "",
    response_model=MotorReading,
    summary="Latest motor reading",
    description="Current speed, power consumption, current, bus voltage and temperature.",
)
def get_motor(source: SourceDep) -> MotorReading:
    return source.read_motor()


@router.get(
    "/history",
    summary="Motor history",
    description="Past motor readings, newest first. Filter with from/to (ISO-8601 UTC) and limit.",
)
def motor_history(params: HistoryDep, storage: StorageDep) -> list[dict]:
    return storage.history("motor", from_ts=params.from_, to_ts=params.to, limit=params.limit)
