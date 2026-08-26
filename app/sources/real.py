"""RealSource — the ONE thing we fill in once the car's hardware is confirmed.

This is the entire reason the codebase is split the way it is. Everything else —
models, storage, API, alerts, stream, dashboard — is finished and runs against
`FakeSource`. When the team knows how data comes off the vehicle (CAN bus vs.
sensors wired to the Pi vs. a mix), ONLY this file changes.

How to fill it in:
  * Add the hardware libraries as imports HERE and nowhere else
    (e.g. `python-can`, `smbus2`, `pyserial`, `gpsd`, a GPIO/ADC lib).
  * In `__init__`, open the bus / serial ports / device handles.
  * In each `read_*`, pull the latest raw values and map them into the matching
    contract model. Do unit conversions here so downstream code stays clean.
  * `read_energy` and `read_snapshot` are inherited from `TelemetrySource`; you
    do NOT need to implement them — they compose your `read_*` methods.

Until then every method raises NotImplementedError so switching
`TELEMETRY_SOURCE=real` fails loudly instead of returning bad data.
"""

from __future__ import annotations

from app.models import (
    BatteryReading,
    LocationReading,
    MotorReading,
    SafetyReading,
    SolarReading,
)
from app.sources.base import TelemetrySource

# TODO(hardware): import the real driver libs here once the interface is known,
#   e.g.
#   import can            # CAN bus (motor controller, BMS)
#   import smbus2         # I2C sensors on the Pi (CO2, temp/humidity)
#   import serial         # GPS module over UART
_HARDWARE_TODO = (
    "RealSource is a stub. The car's hardware interface is not yet known. "
    "Fill in app/sources/real.py once it is; nothing else needs to change."
)


class RealSource(TelemetrySource):
    """Live telemetry from the actual car. Not yet implemented."""

    def __init__(self) -> None:
        # TODO(hardware): open CAN socket / I2C buses / serial ports / GPS here.
        raise NotImplementedError(_HARDWARE_TODO)

    def read_battery(self) -> BatteryReading:
        # TODO(hardware): read BMS (likely CAN) -> map to BatteryReading.
        raise NotImplementedError(_HARDWARE_TODO)

    def read_solar(self) -> SolarReading:
        # TODO(hardware): read MPPT/array telemetry -> map to SolarReading.
        raise NotImplementedError(_HARDWARE_TODO)

    def read_motor(self) -> MotorReading:
        # TODO(hardware): read motor controller (likely CAN) -> map to MotorReading.
        raise NotImplementedError(_HARDWARE_TODO)

    def read_location(self) -> LocationReading:
        # TODO(hardware): read GPS module (UART/NMEA) -> map to LocationReading.
        raise NotImplementedError(_HARDWARE_TODO)

    def read_safety(self) -> SafetyReading:
        # TODO(hardware): read cabin CO2 + temp/humidity (I2C) -> SafetyReading.
        raise NotImplementedError(_HARDWARE_TODO)
