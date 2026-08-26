"""The swappable hardware boundary.

`TelemetrySource` is the ONLY abstraction the rest of the app is allowed to know
about. Routes, storage, alerts, and the stream all depend on this interface, never
on a concrete implementation. Swapping `FakeSource` for `RealSource` therefore
changes nothing outside this package.

Each `read_*` method returns a fully-formed contract model. That is deliberate:
the source is responsible for turning raw hardware values (or simulated ones) into
the team's data contract, so nobody downstream ever touches raw bytes/CAN frames.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.models import (
    BatteryReading,
    EnergyBalance,
    LocationReading,
    MotorReading,
    SafetyReading,
    SolarReading,
    TelemetrySnapshot,
)


class TelemetrySource(ABC):
    """Abstract interface every telemetry source must implement."""

    @abstractmethod
    def read_battery(self) -> BatteryReading: ...

    @abstractmethod
    def read_solar(self) -> SolarReading: ...

    @abstractmethod
    def read_motor(self) -> MotorReading: ...

    @abstractmethod
    def read_location(self) -> LocationReading: ...

    @abstractmethod
    def read_safety(self) -> SafetyReading: ...

    def read_energy(self) -> EnergyBalance:
        """Derived reading. Computed from solar + motor + battery, so it has a
        sensible default implementation that works for ANY source. Concrete
        sources need not override it."""
        from app.energy import compute_energy_balance  # local import avoids a cycle

        return compute_energy_balance(
            solar=self.read_solar(),
            motor=self.read_motor(),
            battery=self.read_battery(),
        )

    def read_snapshot(self) -> TelemetrySnapshot:
        """Bundle the latest of everything into one object for the dashboard."""
        battery = self.read_battery()
        solar = self.read_solar()
        motor = self.read_motor()
        location = self.read_location()
        safety = self.read_safety()
        from app.energy import compute_energy_balance

        energy = compute_energy_balance(solar=solar, motor=motor, battery=battery)
        return TelemetrySnapshot(
            battery=battery,
            solar=solar,
            motor=motor,
            location=location,
            safety=safety,
            energy=energy,
        )
