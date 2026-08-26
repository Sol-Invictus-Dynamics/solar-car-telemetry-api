"""Derived-data computation.

`EnergyBalance` is NOT a raw sensor — it is computed from other readings. Keeping
the formula here (rather than inside a source) means every source, fake or real,
derives energy identically. Sources only supply raw sensor readings.
"""

from __future__ import annotations

from app.config import get_settings
from app.models import BatteryReading, EnergyBalance, MotorReading, SolarReading


def compute_energy_balance(
    *, solar: SolarReading, motor: MotorReading, battery: BatteryReading
) -> EnergyBalance:
    """Net power and a rough range estimate.

    net_w > 0 means the array is out-producing the motor (net charge gain).
    Range is a crude estimate: usable Wh remaining / current motor draw, scaled to
    the current speed. It is intentionally simple — good enough for a live gauge.
    """
    settings = get_settings()

    solar_in_w = solar.power_w
    motor_out_w = motor.power_w
    net_w = solar_in_w - motor_out_w

    usable_wh = settings.battery_capacity_wh * (battery.state_of_charge_pct / 100.0)

    if motor_out_w > 1.0 and motor.speed_kph > 0.1:
        hours_remaining = usable_wh / motor_out_w
        estimated_range_km = max(0.0, hours_remaining * motor.speed_kph)
    else:
        estimated_range_km = 0.0

    return EnergyBalance(
        solar_in_w=round(solar_in_w, 1),
        motor_out_w=round(motor_out_w, 1),
        net_w=round(net_w, 1),
        battery_soc_pct=battery.state_of_charge_pct,
        estimated_range_km=round(estimated_range_km, 1),
    )
