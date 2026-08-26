"""Full-snapshot endpoints: current state, history, and CSV export."""

from __future__ import annotations

import csv
import io

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from app.api.deps import HistoryDep, SourceDep, StorageDep
from app.models import TelemetrySnapshot

router = APIRouter(prefix="/api/telemetry", tags=["telemetry"])


@router.get(
    "",
    response_model=TelemetrySnapshot,
    summary="Full telemetry snapshot",
    description="Latest of everything (battery, solar, motor, location, safety, energy) in one call.",
)
def get_telemetry(source: SourceDep) -> TelemetrySnapshot:
    return source.read_snapshot()


@router.get(
    "/history",
    summary="Telemetry history",
    description=(
        "Historical records across all resources, newest first. Each row is tagged with its "
        "`resource`. Filter with from/to (ISO-8601 UTC) and limit."
    ),
)
def telemetry_history(params: HistoryDep, storage: StorageDep) -> list[dict]:
    return storage.snapshot_history(from_ts=params.from_, to_ts=params.to, limit=params.limit)


@router.get(
    "/export",
    summary="Export telemetry as CSV",
    description="Download historical telemetry for post-race analysis. Currently supports format=csv.",
)
def export_telemetry(params: HistoryDep, storage: StorageDep, format: str = "csv") -> StreamingResponse:
    rows = storage.snapshot_history(from_ts=params.from_, to_ts=params.to, limit=params.limit)

    # Union of all keys so heterogeneous rows (different resources) share a header.
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)

    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=fieldnames or ["resource", "timestamp"])
    writer.writeheader()
    for row in rows:
        writer.writerow(row)
    buffer.seek(0)

    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=telemetry_export.csv"},
    )
