"""Cockpit safety resource: latest reading + history."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import HistoryDep, SourceDep, StorageDep
from app.models import SafetyReading

router = APIRouter(prefix="/api/safety", tags=["safety"])


@router.get(
    "",
    response_model=SafetyReading,
    summary="Latest cockpit safety reading",
    description="Current cabin CO₂, temperature and humidity from the cockpit safety sensors.",
)
def get_safety(source: SourceDep) -> SafetyReading:
    return source.read_safety()


@router.get(
    "/history",
    summary="Safety history",
    description="Past cabin safety readings, newest first. Filter with from/to (ISO-8601 UTC) and limit.",
)
def safety_history(params: HistoryDep, storage: StorageDep) -> list[dict]:
    return storage.history("safety", from_ts=params.from_, to_ts=params.to, limit=params.limit)
