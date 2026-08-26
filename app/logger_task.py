"""Background logging loop.

Once per LOG_INTERVAL_MS it reads the active source, appends every reading to
SQLite (so /history has data), and evaluates the snapshot against thresholds,
upserting any alerts. It runs for the app's lifetime; sessions (start/stop) mark
race runs on top of the continuous log rather than gating it, so the dashboard
always has recent history to show.

Like everything else, it depends only on the source interface and the storage and
alert layers — no hardware knowledge.
"""

from __future__ import annotations

import asyncio

from app.alerts import evaluate_snapshot
from app.config import get_settings
from app.energy import compute_energy_balance
from app.sources import get_source
from app.storage import get_storage


async def logging_loop(stop_event: asyncio.Event) -> None:
    settings = get_settings()
    source = get_source()
    storage = get_storage()
    interval_s = settings.log_interval_ms / 1000.0

    while not stop_event.is_set():
        try:
            battery = source.read_battery()
            solar = source.read_solar()
            motor = source.read_motor()
            location = source.read_location()
            safety = source.read_safety()
            energy = compute_energy_balance(solar=solar, motor=motor, battery=battery)

            storage.log_snapshot_parts(
                {
                    "battery": battery,
                    "solar": solar,
                    "motor": motor,
                    "location": location,
                    "safety": safety,
                    "energy": energy,
                }
            )

            snapshot = source.read_snapshot()
            existing = {a.id: a for a in storage.list_alerts()}
            for alert in evaluate_snapshot(snapshot, settings.thresholds):
                if alert.id in existing and existing[alert.id].acknowledged:
                    continue
                storage.upsert_alert(alert)
        except Exception as exc:  # keep the loop alive; a bad tick shouldn't kill logging
            print(f"[logging_loop] tick failed: {exc!r}")

        try:
            await asyncio.wait_for(stop_event.wait(), timeout=interval_s)
        except asyncio.TimeoutError:
            pass
