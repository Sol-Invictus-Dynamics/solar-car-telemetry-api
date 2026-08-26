"""Driver information.

Stores all drivers and returns the currently selected driver.
"""

from __future__ import annotations

import threading
import time

from app.models import DriverInformation

drivers = {
    1: DriverInformation(
        driver_name="Aneesah Rehman",
        driver_id=1,
        status="Driving",
        heart_rate_bpm=82,
        hydration_pct=91,
        fatigue_pct=18,
        stint_time_minutes=43,
        distance_km=0,
        helmet_connected=True,
    ),

    2: DriverInformation(
        driver_name="Monde Msomi",
        driver_id=2,
        status="Standby",
        heart_rate_bpm=79,
        hydration_pct=94,
        fatigue_pct=12,
        stint_time_minutes=0,
        distance_km=0,
        helmet_connected=True,
    ),

    3: DriverInformation(
        driver_name="Paul Dolski",
        driver_id=3,
        status="Resting",
        heart_rate_bpm=86,
        hydration_pct=89,
        fatigue_pct=24,
        stint_time_minutes=0,
        distance_km=0,
        helmet_connected=True,
    ),

    4: DriverInformation(
        driver_name="Henning Coetzer",
        driver_id=4,
        status="Standby",
        heart_rate_bpm=75,
        hydration_pct=96,
        fatigue_pct=10,
        stint_time_minutes=0,
        distance_km=0,
        helmet_connected=True,
    ),
}

current_driver = 1

def set_current_driver(driver_id: int) -> None:
    """Set the active driver."""

    global current_driver

    if driver_id in drivers:

        for driver in drivers.values():
            if driver.status == "Driving":
                driver.status = "Standby"

        current_driver = driver_id
        drivers[current_driver].status = "Driving"
        drivers[current_driver].stint_time_minutes = 0
        drivers[current_driver].distance_km = 0


def get_all_drivers():
    """Return all drivers."""
    return list(drivers.values())

def get_driver_information() -> DriverInformation:
    """Return the currently selected driver."""
    return drivers[current_driver]

def update_stint_time():
    """Increase the active driver's stint time every minute."""

    while True:

        time.sleep(60)

        drivers[current_driver].stint_time_minutes += 1
        # Assume SPEED 80 km/h
        drivers[current_driver].distance_km += 1.33


threading.Thread(
    target=update_stint_time,
    daemon=True
).start()