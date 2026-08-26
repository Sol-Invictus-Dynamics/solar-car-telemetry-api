"""Energy balance resource (derived)."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import HistoryDep, SourceDep, StorageDep
from app.models import EnergyBalance

router = APIRouter(prefix="/api/energy", tags=["energy"])


@router.get(
    "",
    response_model=EnergyBalance,
    summary="Current energy balance",
    description=(
        "Derived view: solar in vs. motor out, net watts (positive = gaining charge), "
        "battery SoC and a rough range estimate. Answers 'are we gaining or losing charge?'."
    ),
)
def get_energy(source: SourceDep) -> EnergyBalance:
    return source.read_energy()


@router.get(
    "/history",
    summary="Energy balance history",
    description="Past energy-balance records, newest first. Filter with from/to (ISO-8601 UTC) and limit.",
)
def energy_history(params: HistoryDep, storage: StorageDep) -> list[dict]:
    return storage.history("energy", from_ts=params.from_, to_ts=params.to, limit=params.limit)
