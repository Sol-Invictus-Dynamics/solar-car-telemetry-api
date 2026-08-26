"""FastAPI dependencies.

Routes depend on these, never on concrete classes. This is where the "endpoints
depend on the injected TelemetrySource" rule is enforced: a handler asks for
`SourceDep` and receives whatever `TELEMETRY_SOURCE` selected — fake today, real
later — with zero handler changes.
"""

from __future__ import annotations

from datetime import datetime
from typing import Annotated

from fastapi import Depends, Query

from app.config import Settings, get_settings
from app.sources import TelemetrySource, get_source
from app.storage import Storage, get_storage

SourceDep = Annotated[TelemetrySource, Depends(get_source)]
StorageDep = Annotated[Storage, Depends(get_storage)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


class HistoryParams:
    """Shared `?from=&to=&limit=` query params for every /history endpoint."""

    def __init__(
        self,
        from_: Annotated[
            datetime | None,
            Query(alias="from", description="Inclusive start (ISO-8601 UTC)."),
        ] = None,
        to: Annotated[
            datetime | None,
            Query(description="Inclusive end (ISO-8601 UTC)."),
        ] = None,
        limit: Annotated[
            int, Query(ge=1, le=10000, description="Max rows, newest first.")
        ] = 500,
    ) -> None:
        self.from_ = from_
        self.to = to
        self.limit = limit


HistoryDep = Annotated[HistoryParams, Depends(HistoryParams)]
