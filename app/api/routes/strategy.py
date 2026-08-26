"""Strategy recommendation resource."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.deps import SourceDep
from app.models import StrategyRecommendation
from app.strategy import get_strategy_recommendation

router = APIRouter(
    prefix="/api/strategy",
    tags=["strategy"],
)


@router.get(
    "",
    response_model=StrategyRecommendation,
    summary="Current strategy recommendation",
)
def get_strategy(source: SourceDep) -> StrategyRecommendation:
    """Return the current strategy recommendation."""

    snapshot = source.read_snapshot()

    return get_strategy_recommendation(snapshot)