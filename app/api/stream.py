"""Real-time telemetry feed.

The WebSocket at /ws/telemetry is the PRIMARY live feed for the dashboard: it
pushes a full TelemetrySnapshot every STREAM_INTERVAL_MS. An SSE fallback at
/api/telemetry/stream is offered for dashboards that don't want a WebSocket.

Both read through the injected source, so they stream fake data today and real
data later with no change here.
"""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from app.config import get_settings
from app.sources import get_source

router = APIRouter(tags=["stream"])


@router.websocket("/ws/telemetry")
async def telemetry_ws(websocket: WebSocket) -> None:
    """Push a TelemetrySnapshot every STREAM_INTERVAL_MS until the client leaves."""
    await websocket.accept()
    source = get_source()
    interval_s = get_settings().stream_interval_ms / 1000.0
    try:
        while True:
            snapshot = source.read_snapshot()
            await websocket.send_json(snapshot.model_dump(mode="json"))
            await asyncio.sleep(interval_s)
    except WebSocketDisconnect:
        return


@router.get(
    "/api/telemetry/stream",
    summary="Telemetry live feed (Server-Sent Events)",
    description=(
        "Optional SSE fallback for the live feed. Emits a `data:` frame with a full "
        "TelemetrySnapshot every STREAM_INTERVAL_MS. Prefer the /ws/telemetry WebSocket."
    ),
)
async def telemetry_sse() -> StreamingResponse:
    source = get_source()
    interval_s = get_settings().stream_interval_ms / 1000.0

    async def event_generator():
        while True:
            snapshot = source.read_snapshot()
            yield f"data: {snapshot.model_dump_json()}\n\n"
            await asyncio.sleep(interval_s)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
