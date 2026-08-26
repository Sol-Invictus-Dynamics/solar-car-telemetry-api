"""Alert threshold logic, checked at the boundaries."""

from __future__ import annotations

from app.alerts import check_battery, check_motor, check_safety
from app.config import Thresholds
from app.models import BatteryReading, MotorReading, SafetyReading, Severity


T = Thresholds()


def _battery(**kw) -> BatteryReading:
    base = dict(
        state_of_charge_pct=80, voltage_v=96, current_a=-5,
        temperature_c=30, health_pct=98, charging=False,
    )
    base.update(kw)
    return BatteryReading(**base)


def test_battery_soc_warning_boundary():
    # Exactly at the warning threshold -> warning fires.
    alerts = check_battery(_battery(state_of_charge_pct=T.battery_soc_warning_pct), T)
    assert any(a.severity == Severity.warning and "low" in a.message.lower() for a in alerts)


def test_battery_soc_critical_boundary():
    alerts = check_battery(_battery(state_of_charge_pct=T.battery_soc_critical_pct), T)
    assert any(a.severity == Severity.critical for a in alerts)


def test_battery_soc_ok_above_warning():
    alerts = check_battery(_battery(state_of_charge_pct=T.battery_soc_warning_pct + 0.1), T)
    assert all("soc" not in a.id for a in alerts)


def test_battery_temp_critical():
    alerts = check_battery(_battery(temperature_c=T.battery_temp_critical_c), T)
    assert any(a.id == "battery:temp_critical" for a in alerts)


def test_motor_temp_and_speed():
    m = MotorReading(
        speed_kph=T.speed_critical_kph, power_w=1000, current_a=10,
        voltage_v=98, temperature_c=T.motor_temp_warning_c,
    )
    alerts = check_motor(m, T)
    assert any(a.id == "speed:speed_critical" for a in alerts)
    assert any(a.id == "motor:temp_high" for a in alerts)


def test_safety_co2_boundaries():
    warn = check_safety(
        SafetyReading(co2_ppm=T.cabin_co2_warning_ppm, cabin_temp_c=25, cabin_humidity_pct=40), T
    )
    assert any(a.id == "safety:co2_high" for a in warn)

    crit = check_safety(
        SafetyReading(co2_ppm=T.cabin_co2_critical_ppm, cabin_temp_c=25, cabin_humidity_pct=40), T
    )
    assert any(a.id == "safety:co2_critical" for a in crit)


def test_no_alerts_when_nominal():
    assert check_battery(_battery(), T) == []
    nominal_motor = MotorReading(
        speed_kph=60, power_w=1000, current_a=10, voltage_v=98, temperature_c=50
    )
    assert check_motor(nominal_motor, T) == []
