"""Driver information resource."""

from __future__ import annotations

from fastapi import APIRouter

from app.driver import (
    get_driver_information,
    set_current_driver,
    get_all_drivers,
)

from app.models import DriverInformation

router = APIRouter(prefix="/api/driver", tags=["driver"])


@router.get(
    "",
    response_model=DriverInformation,
    summary="Current driver information",
    description=(
        "Returns the current driver's information including heart rate, "
        "hydration level, fatigue estimate, driving status, and helmet connection."
    ),
)
def get_driver() -> DriverInformation:
    """Return the current driver's information."""
    return get_driver_information()

@router.post("/select/{driver_id}")
def select_driver(driver_id: int):
    """Select the active driver."""
    set_current_driver(driver_id)
    return {"message": "Driver changed successfully"}

@router.get("/all")
def all_drivers():
    """Return all available drivers."""
    return get_all_drivers()