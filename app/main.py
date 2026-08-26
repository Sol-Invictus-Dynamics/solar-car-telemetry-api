"""Application wiring.

Assembles the app from the finished layers: CORS, all resource routers, the
stream, and the background logging loop. Nothing here knows about hardware — it
just wires the source interface (whatever config selected) into FastAPI.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import ALL_ROUTERS
from app.api.stream import router as stream_router
from app.config import get_settings
from app.logger_task import logging_loop

DESCRIPTION = """
Hardware-agnostic telemetry API for a solar challenge car.

Live vitals (battery, solar, motor, location, cockpit safety) plus derived energy
balance and threshold alerts, served over REST and a WebSocket. All data currently
comes from a realistic **fake** source; switching to live car data is a one-file
change (`app/sources/real.py`) selected by the `TELEMETRY_SOURCE` env var.
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Start the background logger that fills SQLite history and raises alerts.
    stop_event = asyncio.Event()
    task = asyncio.create_task(logging_loop(stop_event))
    try:
        yield
    finally:
        stop_event.set()
        task.cancel()
        try:
            await task
        except (asyncio.CancelledError, Exception):
            pass


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Solar Car Telemetry API",
        description=DESCRIPTION,
        version="0.1.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    for router in ALL_ROUTERS:
        app.include_router(router)
    app.include_router(stream_router)

    # Serve the live dashboard: a single self-contained page that consumes the
    # /ws/telemetry WebSocket. It's a plain static asset — no build step — and the
    # canonical example of a client against this API.
    static_dir = Path(__file__).resolve().parent.parent / "static"
    if static_dir.is_dir():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

        @app.get("/", include_in_schema=False)
        def dashboard() -> FileResponse:
            return FileResponse(str(static_dir / "index.html"))

    return app


app = create_app()
