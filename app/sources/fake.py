"""FakeSource — realistic simulated telemetry. USE THIS NOW.

This lets the whole API, storage, alerts, dashboard, and tests be built and run
today, before anyone knows how data comes off the real car. The numbers are not
random noise — they evolve on a slow shared "drive" model (a virtual lap) so the
dashboard shows plausible, correlated behaviour: climbing a hill drops SoC and
raises motor temp; passing cloud cuts solar; the car speeds up and slows down.

None of this simulation logic leaks outside `sources/` — downstream code only ever
sees finished contract models.
"""

from __future__ import annotations

import math
import random
import time

from app.models import (
    BatteryReading,
    LocationReading,
    MotorReading,
    SafetyReading,
    SolarReading,
)
from app.sources.base import TelemetrySource

# A loose track loop near a plausible solar-challenge route (outback Australia).
_ROUTE_CENTER_LAT = -23.698
_ROUTE_CENTER_LON = 133.881
_ROUTE_RADIUS_DEG = 0.05


class FakeSource(TelemetrySource):
    """Deterministic-ish simulator driven by wall-clock time.

    State evolves continuously from `time.monotonic()`, so repeated reads a second
    apart produce smoothly-changing values — exactly what a live feed should show.
    A small amount of per-read jitter mimics sensor noise.
    """

    def __init__(self, *, seed: int | None = None, start_soc_pct: float = 82.0) -> None:
        self._rng = random.Random(seed)
        self._t0 = time.monotonic()
        # SoC drifts down over a run; we track it so battery/energy stay consistent.
        self._soc = start_soc_pct

    # -- helpers ---------------------------------------------------------------

    def _elapsed(self) -> float:
        return time.monotonic() - self._t0

    def _jitter(self, scale: float) -> float:
        return self._rng.uniform(-scale, scale)

    def _drive_phase(self) -> float:
        """0..2π position around the virtual lap, ~120s per lap."""
        return (self._elapsed() / 120.0) * 2 * math.pi

    def _speed_kph(self) -> float:
        """Speed oscillates 40–95 km/h over the lap with some noise."""
        phase = self._drive_phase()
        base = 67.5 + 27.5 * math.sin(phase)
        return max(0.0, base + self._jitter(2.0))

    def _sun_factor(self) -> float:
        """0..1 solar availability: a daily arc modulated by passing clouds."""
        # Slow arc (sun rising/setting over ~1 hour of sim) plus faster cloud dips.
        arc = 0.5 + 0.5 * math.sin(self._elapsed() / 3600.0 * 2 * math.pi - math.pi / 2)
        arc = max(0.15, arc)
        cloud = 1.0 - 0.4 * max(0.0, math.sin(self._elapsed() / 45.0))
        return max(0.05, min(1.0, arc * cloud))

    def _advance_soc(self, net_w: float) -> None:
        """Integrate net power into SoC so the battery slowly charges/drains."""
        # Very small step per read; capacity assumed large. Clamp to [3, 100].
        self._soc = max(3.0, min(100.0, self._soc + net_w * 1e-5))

    # -- readings --------------------------------------------------------------

    def read_solar(self) -> SolarReading:
        sun = self._sun_factor()
        power_w = round(1200.0 * sun + self._jitter(20.0), 1)
        voltage_v = round(96.0 + self._jitter(1.5), 2)
        current_a = round(power_w / max(voltage_v, 1.0), 2)
        return SolarReading(
            power_w=max(0.0, power_w),
            voltage_v=voltage_v,
            current_a=current_a,
            panel_temp_c=round(35.0 + 20.0 * sun + self._jitter(1.5), 1),
            efficiency_pct=round(22.0 + 2.0 * sun + self._jitter(0.5), 1),
        )

    def read_motor(self) -> MotorReading:
        speed = self._speed_kph()
        # Power roughly scales with speed^2 (drag), plus baseline.
        power_w = round(150.0 + 0.28 * speed * speed + self._jitter(30.0), 1)
        voltage_v = round(98.0 + self._jitter(1.0), 2)
        current_a = round(power_w / max(voltage_v, 1.0), 2)
        temp_c = round(45.0 + 0.35 * speed + self._jitter(1.5), 1)
        return MotorReading(
            speed_kph=round(speed, 1),
            power_w=max(0.0, power_w),
            current_a=current_a,
            voltage_v=voltage_v,
            temperature_c=temp_c,
        )

    def read_battery(self) -> BatteryReading:
        solar = self.read_solar()
        motor = self.read_motor()
        net_w = solar.power_w - motor.power_w
        self._advance_soc(net_w)

        charging = net_w > 0
        # Pack current sign convention: + charging, - discharging.
        voltage_v = round(96.0 + (self._soc - 50.0) * 0.06 + self._jitter(0.4), 2)
        current_a = round(net_w / max(voltage_v, 1.0), 2)
        return BatteryReading(
            state_of_charge_pct=round(self._soc, 1),
            voltage_v=voltage_v,
            current_a=current_a,
            temperature_c=round(30.0 + abs(current_a) * 0.15 + self._jitter(1.0), 1),
            health_pct=round(97.0 + self._jitter(0.3), 1),
            charging=charging,
        )

    def read_location(self) -> LocationReading:
        phase = self._drive_phase()
        lat = _ROUTE_CENTER_LAT + _ROUTE_RADIUS_DEG * math.sin(phase)
        lon = _ROUTE_CENTER_LON + _ROUTE_RADIUS_DEG * math.cos(phase)
        # Heading is the tangent to the circular path.
        heading = (math.degrees(phase) + 90.0) % 360.0
        return LocationReading(
            latitude=round(lat, 6),
            longitude=round(lon, 6),
            altitude_m=round(580.0 + 40.0 * math.sin(phase * 2) + self._jitter(2.0), 1),
            speed_kph=round(self._speed_kph(), 1),
            heading_deg=round(heading, 1),
        )

    def read_safety(self) -> SafetyReading:
        # CO2 slowly builds with the cabin sealed, vented periodically.
        vent = max(0.0, math.sin(self._elapsed() / 90.0))
        co2 = 600.0 + 900.0 * (1.0 - vent) + self._jitter(40.0)
        return SafetyReading(
            co2_ppm=round(max(400.0, co2), 0),
            cabin_temp_c=round(28.0 + 6.0 * self._sun_factor() + self._jitter(0.5), 1),
            cabin_humidity_pct=round(40.0 + self._jitter(3.0), 1),
        )
