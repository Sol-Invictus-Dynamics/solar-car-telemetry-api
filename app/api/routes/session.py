"""Session control: start/stop a logging run (a race).

Scope note: this is deliberately just start/stop of a logging run — NOT race-event
CRUD, which the brief puts out of scope. One car, one run at a time.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.api.deps import StorageDep

router = APIRouter(prefix="/api/session", tags=["session"])


@router.post(
    "/start",
    summary="Start a logging session",
    description="Begin a race run. Returns the session record. Optional ?name= labels the run.",
)
def start_session(storage: StorageDep, name: str | None = None) -> dict:
    if storage.active_session() is not None:
        raise HTTPException(status_code=409, detail="A session is already active; stop it first.")
    return storage.start_session(name)


@router.post(
    "/stop",
    summary="Stop the active logging session",
    description="End the current race run. Returns the closed session record.",
)
def stop_session(storage: StorageDep) -> dict:
    session = storage.stop_active_session()
    if session is None:
        raise HTTPException(status_code=404, detail="No active session to stop.")
    return session
