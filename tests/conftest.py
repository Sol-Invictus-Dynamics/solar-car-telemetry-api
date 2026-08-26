"""Test fixtures.

Each test gets an app wired to a fresh in-memory-ish SQLite file and the fake
source, with the background logging loop disabled so tests are deterministic (they
log rows explicitly when they need history).
"""

from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient


@pytest.fixture
def client(monkeypatch, tmp_path):
    # Point storage at a throwaway db and force the fake source.
    db_file = tmp_path / "test.db"
    monkeypatch.setenv("TELEMETRY_SOURCE", "fake")
    monkeypatch.setenv("DB_PATH", str(db_file))

    # Clear cached singletons so env vars above take effect.
    from app import config, sources, storage

    config.get_settings.cache_clear()
    sources.get_source.cache_clear()
    storage.get_storage.cache_clear()

    # Import app AFTER env is set. Disable the background loop for determinism by
    # patching it to a no-op before the app starts its lifespan.
    import app.main as main_module

    async def _noop_loop(stop_event):
        await stop_event.wait()

    monkeypatch.setattr(main_module, "logging_loop", _noop_loop)
    app = main_module.create_app()

    with TestClient(app) as c:
        yield c

    config.get_settings.cache_clear()
    sources.get_source.cache_clear()
    storage.get_storage.cache_clear()
