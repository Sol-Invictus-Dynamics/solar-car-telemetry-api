"""Alert rules: turn readings into Alert objects by comparing to thresholds.

Pure functions — no I/O. Given a snapshot (or individual readings) and the config
thresholds, return the alerts that currently apply. Persisting/serving them is the
storage and API layers' job. Alert `id`s are stable per (source, condition) so the
same ongoing condition updates one row instead of spamming new alerts every tick.
"""

from __future__ import annotations

from app.config import Thresholds
from app.models import (
    Alert,
    AlertSource,
    BatteryReading,
    MotorReading,
    SafetyReading,
    Severity,
    TelemetrySnapshot,
)


def _alert(
    *,
    source: AlertSource,
    condition: str,
    severity: Severity,
    message: str,
    value: float,
    threshold: float,
) -> Alert:
    return Alert(
        id=f"{source.value}:{condition}",
        severity=severity,
        source=source,
        message=message,
        value=round(value, 2),
        threshold=threshold,
    )


def check_battery(reading: BatteryReading, t: Thresholds) -> list[Alert]:
    out: list[Alert] = []
    soc = reading.state_of_charge_pct
    if soc <= t.battery_soc_critical_pct:
        out.append(_alert(source=AlertSource.battery, condition="soc_critical",
                          severity=Severity.critical,
                          message=f"Battery critically low at {soc:.0f}%",
                          value=soc, threshold=t.battery_soc_critical_pct))
    elif soc <= t.battery_soc_warning_pct:
        out.append(_alert(source=AlertSource.battery, condition="soc_low",
                          severity=Severity.warning,
                          message=f"Battery low at {soc:.0f}%",
                          value=soc, threshold=t.battery_soc_warning_pct))

    temp = reading.temperature_c
    if temp >= t.battery_temp_critical_c:
        out.append(_alert(source=AlertSource.battery, condition="temp_critical",
                          severity=Severity.critical,
                          message=f"Battery over-temperature at {temp:.0f}°C",
                          value=temp, threshold=t.battery_temp_critical_c))
    elif temp >= t.battery_temp_warning_c:
        out.append(_alert(source=AlertSource.battery, condition="temp_high",
                          severity=Severity.warning,
                          message=f"Battery temperature high at {temp:.0f}°C",
                          value=temp, threshold=t.battery_temp_warning_c))
    return out


def check_motor(reading: MotorReading, t: Thresholds) -> list[Alert]:
    out: list[Alert] = []
    temp = reading.temperature_c
    if temp >= t.motor_temp_critical_c:
        out.append(_alert(source=AlertSource.motor, condition="temp_critical",
                          severity=Severity.critical,
                          message=f"Motor over-temperature at {temp:.0f}°C",
                          value=temp, threshold=t.motor_temp_critical_c))
    elif temp >= t.motor_temp_warning_c:
        out.append(_alert(source=AlertSource.motor, condition="temp_high",
                          severity=Severity.warning,
                          message=f"Motor temperature high at {temp:.0f}°C",
                          value=temp, threshold=t.motor_temp_warning_c))

    speed = reading.speed_kph
    if speed >= t.speed_critical_kph:
        out.append(_alert(source=AlertSource.speed, condition="speed_critical",
                          severity=Severity.critical,
                          message=f"Speed {speed:.0f} km/h over hard limit",
                          value=speed, threshold=t.speed_critical_kph))
    elif speed >= t.speed_warning_kph:
        out.append(_alert(source=AlertSource.speed, condition="speed_high",
                          severity=Severity.warning,
                          message=f"Speed {speed:.0f} km/h approaching limit",
                          value=speed, threshold=t.speed_warning_kph))
    return out


def check_safety(reading: SafetyReading, t: Thresholds) -> list[Alert]:
    out: list[Alert] = []
    co2 = reading.co2_ppm
    if co2 >= t.cabin_co2_critical_ppm:
        out.append(_alert(source=AlertSource.safety, condition="co2_critical",
                          severity=Severity.critical,
                          message=f"Cabin CO₂ critical at {co2:.0f} ppm",
                          value=co2, threshold=t.cabin_co2_critical_ppm))
    elif co2 >= t.cabin_co2_warning_ppm:
        out.append(_alert(source=AlertSource.safety, condition="co2_high",
                          severity=Severity.warning,
                          message=f"Cabin CO₂ elevated at {co2:.0f} ppm",
                          value=co2, threshold=t.cabin_co2_warning_ppm))

    temp = reading.cabin_temp_c
    if temp >= t.cabin_temp_critical_c:
        out.append(_alert(source=AlertSource.safety, condition="cabin_temp_critical",
                          severity=Severity.critical,
                          message=f"Cabin over-temperature at {temp:.0f}°C",
                          value=temp, threshold=t.cabin_temp_critical_c))
    elif temp >= t.cabin_temp_warning_c:
        out.append(_alert(source=AlertSource.safety, condition="cabin_temp_high",
                          severity=Severity.warning,
                          message=f"Cabin temperature high at {temp:.0f}°C",
                          value=temp, threshold=t.cabin_temp_warning_c))
    return out


def evaluate_snapshot(snapshot: TelemetrySnapshot, t: Thresholds) -> list[Alert]:
    """Run every rule against a full snapshot and return all active alerts."""
    return [
        *check_battery(snapshot.battery, t),
        *check_motor(snapshot.motor, t),
        *check_safety(snapshot.safety, t),
    ]
