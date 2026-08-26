"""Endpoint status + shape tests, and that FakeSource validates against models."""

from __future__ import annotations

from app.models import (
    BatteryReading,
    EnergyBalance,
    LocationReading,
    MotorReading,
    SafetyReading,
    SolarReading,
    TelemetrySnapshot,
)
from app.sources.fake import FakeSource


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_reading_endpoints_shape(client):
    cases = {
        "/api/battery": BatteryReading,
        "/api/solar": SolarReading,
        "/api/motor": MotorReading,
        "/api/location": LocationReading,
        "/api/safety": SafetyReading,
        "/api/energy": EnergyBalance,
    }
    for path, model in cases.items():
        r = client.get(path)
        assert r.status_code == 200, path
        # Round-trips through the contract model -> shape is correct.
        model.model_validate(r.json())


def test_snapshot_endpoint(client):
    r = client.get("/api/telemetry")
    assert r.status_code == 200
    snap = TelemetrySnapshot.model_validate(r.json())
    assert snap.battery.state_of_charge_pct >= 0


def test_fake_source_validates_against_models():
    src = FakeSource(seed=1)
    BatteryReading.model_validate(src.read_battery().model_dump())
    SolarReading.model_validate(src.read_solar().model_dump())
    MotorReading.model_validate(src.read_motor().model_dump())
    LocationReading.model_validate(src.read_location().model_dump())
    SafetyReading.model_validate(src.read_safety().model_dump())
    EnergyBalance.model_validate(src.read_energy().model_dump())
    TelemetrySnapshot.model_validate(src.read_snapshot().model_dump())


def test_energy_net_sign(client):
    r = client.get("/api/energy").json()
    assert r["net_w"] == round(r["solar_in_w"] - r["motor_out_w"], 1)
