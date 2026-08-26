"""SQLite storage: logging + history queries.

This layer knows nothing about hardware and nothing about HTTP. It accepts and
returns contract models. Each reading kind gets its own table; every row stores
the reading as JSON plus an indexed `timestamp` column so `/history` queries by
time range are fast and the schema never has to change when a model gains a field.

Alerts and sessions also live here so they survive a restart.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from pydantic import BaseModel

from app.models import (
    Alert,
    BatteryReading,
    EnergyBalance,
    LocationReading,
    MotorReading,
    SafetyReading,
    SolarReading,
    utc_now,
)

# Map a resource name -> (table, model class) so history is one generic code path.
READING_TABLES: dict[str, type[BaseModel]] = {
    "battery": BatteryReading,
    "solar": SolarReading,
    "motor": MotorReading,
    "location": LocationReading,
    "safety": SafetyReading,
    "energy": EnergyBalance,
}


class Storage:
    """Thin wrapper over a sqlite3 connection. One instance per app."""

    def __init__(self, db_path: str) -> None:
        self._path = db_path
        # check_same_thread=False: FastAPI may touch this from the logging task and
        # request handlers. We serialise writes ourselves via short-lived calls.
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    # -- schema ----------------------------------------------------------------

    def _init_schema(self) -> None:
        cur = self._conn.cursor()
        for table in READING_TABLES:
            cur.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {table} (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    data      TEXT NOT NULL
                )
                """
            )
            cur.execute(
                f"CREATE INDEX IF NOT EXISTS idx_{table}_ts ON {table}(timestamp)"
            )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS alerts (
                id           TEXT PRIMARY KEY,
                timestamp    TEXT NOT NULL,
                acknowledged INTEGER NOT NULL DEFAULT 0,
                data         TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                name       TEXT,
                started_at TEXT NOT NULL,
                stopped_at TEXT
            )
            """
        )
        self._conn.commit()

    # -- readings --------------------------------------------------------------

    def log_reading(self, resource: str, reading: BaseModel) -> None:
        if resource not in READING_TABLES:
            raise ValueError(f"Unknown resource {resource!r}")
        self._conn.execute(
            f"INSERT INTO {resource} (timestamp, data) VALUES (?, ?)",
            (self._ts(reading), reading.model_dump_json()),
        )
        self._conn.commit()

    def log_snapshot_parts(self, parts: dict[str, BaseModel]) -> None:
        """Log every component of a snapshot in one transaction."""
        for resource, reading in parts.items():
            self._conn.execute(
                f"INSERT INTO {resource} (timestamp, data) VALUES (?, ?)",
                (self._ts(reading), reading.model_dump_json()),
            )
        self._conn.commit()

    def history(
        self,
        resource: str,
        *,
        from_ts: datetime | None = None,
        to_ts: datetime | None = None,
        limit: int = 500,
    ) -> list[dict]:
        if resource not in READING_TABLES:
            raise ValueError(f"Unknown resource {resource!r}")
        model_cls = READING_TABLES[resource]
        clauses: list[str] = []
        params: list[object] = []
        if from_ts is not None:
            clauses.append("timestamp >= ?")
            params.append(from_ts.isoformat())
        if to_ts is not None:
            clauses.append("timestamp <= ?")
            params.append(to_ts.isoformat())
        where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(int(limit))
        rows = self._conn.execute(
            f"SELECT data FROM {resource} {where} ORDER BY timestamp DESC LIMIT ?",
            params,
        ).fetchall()
        # Re-validate through the model so the API always returns contract shapes.
        return [model_cls.model_validate_json(r["data"]).model_dump(mode="json") for r in rows]

    def snapshot_history(
        self,
        *,
        from_ts: datetime | None = None,
        to_ts: datetime | None = None,
        limit: int = 500,
    ) -> list[dict]:
        """Rows across all reading tables, flattened, newest first, for export."""
        combined: list[dict] = []
        for resource in READING_TABLES:
            for record in self.history(resource, from_ts=from_ts, to_ts=to_ts, limit=limit):
                combined.append({"resource": resource, **record})
        combined.sort(key=lambda r: r["timestamp"], reverse=True)
        return combined[:limit]

    # -- alerts ----------------------------------------------------------------

    def upsert_alert(self, alert: Alert) -> None:
        self._conn.execute(
            """
            INSERT INTO alerts (id, timestamp, acknowledged, data)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                acknowledged=excluded.acknowledged, data=excluded.data
            """,
            (alert.id, self._ts(alert), int(alert.acknowledged), alert.model_dump_json()),
        )
        self._conn.commit()

    def list_alerts(self, *, active_only: bool = False) -> list[Alert]:
        query = "SELECT data FROM alerts"
        if active_only:
            query += " WHERE acknowledged = 0"
        query += " ORDER BY timestamp DESC"
        rows = self._conn.execute(query).fetchall()
        return [Alert.model_validate_json(r["data"]) for r in rows]

    def acknowledge_alert(self, alert_id: str) -> Alert | None:
        row = self._conn.execute(
            "SELECT data FROM alerts WHERE id = ?", (alert_id,)
        ).fetchone()
        if row is None:
            return None
        alert = Alert.model_validate_json(row["data"])
        alert.acknowledged = True
        self.upsert_alert(alert)
        return alert

    # -- sessions --------------------------------------------------------------

    def start_session(self, name: str | None) -> dict:
        started = utc_now().isoformat()
        cur = self._conn.execute(
            "INSERT INTO sessions (name, started_at) VALUES (?, ?)", (name, started)
        )
        self._conn.commit()
        return {"id": cur.lastrowid, "name": name, "started_at": started, "stopped_at": None}

    def stop_active_session(self) -> dict | None:
        row = self._conn.execute(
            "SELECT id, name, started_at FROM sessions WHERE stopped_at IS NULL "
            "ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        stopped = utc_now().isoformat()
        self._conn.execute(
            "UPDATE sessions SET stopped_at = ? WHERE id = ?", (stopped, row["id"])
        )
        self._conn.commit()
        return {
            "id": row["id"],
            "name": row["name"],
            "started_at": row["started_at"],
            "stopped_at": stopped,
        }

    def active_session(self) -> dict | None:
        row = self._conn.execute(
            "SELECT id, name, started_at FROM sessions WHERE stopped_at IS NULL "
            "ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None

    # -- misc ------------------------------------------------------------------

    @staticmethod
    def _ts(model: BaseModel) -> str:
        ts = getattr(model, "timestamp", None)
        if isinstance(ts, datetime):
            return ts.isoformat()
        return datetime.now(timezone.utc).isoformat()

    def close(self) -> None:
        self._conn.close()
