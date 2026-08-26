"""Alerts: list current/all alerts and acknowledge them.

Reads are served from storage, which the background logging loop keeps current by
evaluating each tick's snapshot against the thresholds. A GET can also refresh on
demand so a client that just connected sees live conditions immediately.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from app.alerts import evaluate_snapshot
from app.api.deps import SettingsDep, SourceDep, StorageDep
from app.models import Alert

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get(
    "",
    response_model=list[Alert],
    summary="List alerts",
    description="All alerts, or only unacknowledged ones with ?active=true. Newest first.",
)
def list_alerts(
    source: SourceDep,
    storage: StorageDep,
    settings: SettingsDep,
    active: bool = False,
) -> list[Alert]:
    # Refresh from the current snapshot so newly-crossed thresholds show up now.
    for alert in evaluate_snapshot(source.read_snapshot(), settings.thresholds):
        existing = {a.id: a for a in storage.list_alerts()}
        if alert.id in existing and existing[alert.id].acknowledged:
            continue  # don't re-raise something a human already acked
        storage.upsert_alert(alert)
    return storage.list_alerts(active_only=active)


@router.post(
    "/{alert_id}/acknowledge",
    response_model=Alert,
    summary="Acknowledge an alert",
    description="Mark an alert acknowledged so it drops out of the active list.",
)
def acknowledge(alert_id: str, storage: StorageDep) -> Alert:
    alert = storage.acknowledge_alert(alert_id)
    if alert is None:
        raise HTTPException(status_code=404, detail=f"No alert with id {alert_id!r}")
    return alert
