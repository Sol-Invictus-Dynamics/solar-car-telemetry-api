"""Central configuration.

Everything tunable lives here and is overridable via environment variables so the
same code runs on a laptop (fake data) and on the Pi (real data) with no edits.

Pydantic-settings reads env vars automatically; field names map to UPPER_SNAKE env
vars. Nested threshold values use the `TelemetryThresholds` group.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Thresholds(BaseSettings):
    """Alert thresholds. Override individually, e.g. `BATTERY_SOC_CRITICAL_PCT=8`."""

    model_config = SettingsConfigDict(env_prefix="", extra="ignore")

    # Battery state of charge
    battery_soc_warning_pct: float = Field(default=25.0)
    battery_soc_critical_pct: float = Field(default=10.0)
    # Battery temperature
    battery_temp_warning_c: float = Field(default=45.0)
    battery_temp_critical_c: float = Field(default=55.0)
    # Motor temperature
    motor_temp_warning_c: float = Field(default=90.0)
    motor_temp_critical_c: float = Field(default=110.0)
    # Cabin CO2
    cabin_co2_warning_ppm: float = Field(default=1500.0)
    cabin_co2_critical_ppm: float = Field(default=2500.0)
    # Cabin temperature
    cabin_temp_warning_c: float = Field(default=35.0)
    cabin_temp_critical_c: float = Field(default=42.0)
    # Speed (regulation / safety limit)
    speed_warning_kph: float = Field(default=100.0)
    speed_critical_kph: float = Field(default=120.0)


class Settings(BaseSettings):
    """App-wide settings. Values come from env vars or an optional `.env` file."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Which source layer to use: "fake" (simulator) or "real" (hardware stub).
    telemetry_source: str = Field(default="fake", description="fake | real")

    # How often the stream pushes and the logger records, in milliseconds.
    stream_interval_ms: int = Field(default=1000)
    log_interval_ms: int = Field(default=1000)

    # SQLite database file for history.
    db_path: str = Field(default="telemetry.db")

    # CORS origins allowed to hit the API (comma-separated in env).
    cors_origins: list[str] = Field(default=["*"])

    # Battery pack usable energy, used for the range estimate (Wh).
    battery_capacity_wh: float = Field(default=5000.0)

    thresholds: Thresholds = Field(default_factory=Thresholds)


@lru_cache
def get_settings() -> Settings:
    """Cached singleton so every module sees the same config."""
    return Settings()
