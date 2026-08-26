"""History filters, export, alerts endpoint, and session control."""

from __future__ import annotations

from datetime import timedelta

from app.models import BatteryReading, utc_now
from app.storage import get_storage


def _seed_battery_rows(n: int, spacing_s: int = 60):
    storage = get_storage()
    now = utc_now()
    for i in range(n):
        reading = BatteryReading(
            state_of_charge_pct=50 + i, voltage_v=96, current_a=-5,
            temperature_c=30, health_pct=98, charging=False,
            timestamp=now - timedelta(seconds=spacing_s * (n - i)),
        )
        storage.log_reading("battery", reading)


def test_history_respects_limit(client):
    _seed_battery_rows(10)
    r = client.get("/api/battery/history?limit=3")
    assert r.status_code == 200
    assert len(r.json()) == 3


def test_history_respects_time_range(client):
    _seed_battery_rows(10, spacing_s=60)
    # Only rows within the last 3.5 minutes (~3 rows) should return.
    cutoff = (utc_now() - timedelta(minutes=3, seconds=30)).isoformat()
    # Pass via params so the +00:00 offset is URL-encoded correctly.
    r = client.get("/api/battery/history", params={"from": cutoff, "limit": 100})
    assert r.status_code == 200
    assert 0 < len(r.json()) <= 4


def test_export_csv(client):
    _seed_battery_rows(3)
    r = client.get("/api/telemetry/export?format=csv&limit=100")
    assert r.status_code == 200
    assert "text/csv" in r.headers["content-type"]
    assert "resource" in r.text.splitlines()[0]


def test_alerts_endpoint(client):
    r = client.get("/api/alerts")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_session_start_stop(client):
    r1 = client.post("/api/session/start?name=test-run")
    assert r1.status_code == 200
    assert r1.json()["name"] == "test-run"

    # Second start while active -> conflict.
    assert client.post("/api/session/start").status_code == 409

    r2 = client.post("/api/session/stop")
    assert r2.status_code == 200
    assert r2.json()["stopped_at"] is not None

    # Nothing active now -> 404.
    assert client.post("/api/session/stop").status_code == 404
