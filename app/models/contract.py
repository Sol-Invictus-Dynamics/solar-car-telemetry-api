"""The data contract.

Every model the whole team codes against lives here. These are plain Pydantic
v2 models with NO knowledge of hardware, storage, or transport — a `BatteryReading`
looks identical whether it came from a real CAN bus or the fake simulator.

Conventions:
  * Every reading carries a UTC ISO-8601 `timestamp`.
  * Units are baked into field names (`_v`, `_a`, `_w`, `_kph`, `_c`, `_pct`, ...).
  * Sign conventions are documented where they matter (battery/energy current).
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    """Timezone-aware UTC now. Pydantic serialises this to ISO-8601 with offset."""
    return datetime.now(timezone.utc)


class Reading(BaseModel):
    """Base for every sensor reading: guarantees a UTC timestamp."""

    timestamp: datetime = Field(
        default_factory=utc_now,
        description="UTC ISO-8601 instant the reading was taken.",
    )


class BatteryReading(Reading):
    state_of_charge_pct: float = Field(..., ge=0, le=100, description="Battery state of charge (%).")
    voltage_v: float = Field(..., description="Pack voltage (V).")
    current_a: float = Field(
        ..., description="Pack current (A). Positive = charging, negative = discharging."
    )
    temperature_c: float = Field(..., description="Pack temperature (°C).")
    health_pct: float = Field(..., ge=0, le=100, description="State of health (%).")
    charging: bool = Field(..., description="True when net current is into the pack.")


class SolarReading(Reading):
    power_w: float = Field(..., ge=0, description="Instantaneous array output (W).")
    voltage_v: float = Field(..., description="Array voltage (V).")
    current_a: float = Field(..., description="Array current (A).")
    panel_temp_c: float = Field(..., description="Panel surface temperature (°C).")
    efficiency_pct: float = Field(..., ge=0, le=100, description="Array conversion efficiency (%).")


class MotorReading(Reading):
    speed_kph: float = Field(..., ge=0, description="Vehicle speed from the motor controller (km/h).")
    power_w: float = Field(..., ge=0, description="Motor power consumption (W).")
    current_a: float = Field(..., description="Motor current (A).")
    voltage_v: float = Field(..., description="Motor bus voltage (V).")
    temperature_c: float = Field(..., description="Motor/controller temperature (°C).")


class LocationReading(Reading):
    latitude: float = Field(..., ge=-90, le=90, description="GPS latitude (decimal degrees).")
    longitude: float = Field(..., ge=-180, le=180, description="GPS longitude (decimal degrees).")
    altitude_m: float = Field(..., description="Altitude above sea level (m).")
    speed_kph: float = Field(..., ge=0, description="Ground speed from GPS (km/h).")
    heading_deg: float = Field(..., ge=0, lt=360, description="Compass heading (degrees, 0=N).")


class SafetyReading(Reading):
    """Cockpit safety sensors — CO₂ and cabin climate."""

    co2_ppm: float = Field(..., ge=0, description="Cabin CO₂ concentration (ppm).")
    cabin_temp_c: float = Field(..., description="Cabin temperature (°C).")
    cabin_humidity_pct: float = Field(..., ge=0, le=100, description="Cabin relative humidity (%).")


class EnergyBalance(Reading):
    """Derived, not a raw sensor. Answers 'are we gaining or losing charge?'."""

    solar_in_w: float = Field(..., description="Power coming in from the array (W).")
    motor_out_w: float = Field(..., description="Power going out to the motor (W).")
    net_w: float = Field(
        ..., description="solar_in - motor_out (W). Positive = gaining charge, negative = losing."
    )
    battery_soc_pct: float = Field(..., ge=0, le=100, description="Current battery SoC (%).")
    estimated_range_km: float = Field(..., ge=0, description="Rough remaining range at current draw (km).")


class Severity(str, Enum):
    info = "info"
    warning = "warning"
    critical = "critical"


class AlertSource(str, Enum):
    battery = "battery"
    solar = "solar"
    motor = "motor"
    safety = "safety"
    speed = "speed"


class Alert(Reading):
    id: str = Field(..., description="Stable identifier for this alert instance.")
    severity: Severity = Field(..., description="info | warning | critical.")
    source: AlertSource = Field(..., description="Which subsystem raised the alert.")
    message: str = Field(..., description="Human-readable description.")
    value: float = Field(..., description="The reading value that triggered the alert.")
    threshold: float = Field(..., description="The threshold that was crossed.")
    acknowledged: bool = Field(default=False, description="True once a client has acked it.")


class TelemetrySnapshot(Reading):
    """The dashboard's single-call 'current state' view: latest of everything."""

    battery: BatteryReading
    solar: SolarReading
    motor: MotorReading
    location: LocationReading
    safety: SafetyReading
    energy: EnergyBalance

class DriverInformation(Reading):
    """Current driver information and wellbeing."""

    driver_name: str = Field(
        ...,
        description="Name of the current driver."
    )

    driver_id: int = Field(
        ...,
        description="Driver identifier."
    )

    status: str = Field(
        ...,
        description="Driving, Resting or Standby."
    )

    heart_rate_bpm: int = Field(
        ...,
        ge=0,
        description="Current heart rate."
    )

    hydration_pct: float = Field(
        ...,
        ge=0,
        le=100,
        description="Estimated hydration level (%)."
    )

    fatigue_pct: float = Field(
        ...,
        ge=0,
        le=100,
        description="Estimated driver fatigue (%)."
    )

    stint_time_minutes: int = Field(
        ...,
        ge=0,
        description="Current driving stint duration."
    )

    distance_km: float = Field(
    ...,
    ge=0,
    description="Distance driven during the current stint (km)."
    )

    helmet_connected: bool = Field(
        ...,
        description="True when the driver's helmet telemetry is connected."
    )

class StrategyRecommendation(Reading):
    """Single strategy recommendation."""

    code: str = Field(
        ...,
        description="Unique recommendation code."
    )

    priority: str = Field(
        ...,
        description="LOW, MEDIUM, HIGH or CRITICAL."
    )

    title: str = Field(
        ...,
        description="Recommendation title."
    )

    reason: str = Field(
        ...,
        description="Why this recommendation was generated."
    )

    recommended_action: str = Field(
        ...,
        description="Suggested action for the driver or race team."
    )