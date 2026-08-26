"""Storage layer. `get_storage()` returns the shared Storage instance."""

from __future__ import annotations

from functools import lru_cache

from app.config import get_settings
from app.storage.db import READING_TABLES, Storage

__all__ = ["Storage", "READING_TABLES", "get_storage"]


@lru_cache
def get_storage() -> Storage:
    return Storage(get_settings().db_path)
