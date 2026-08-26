"""Strategy recommendation engine."""

from __future__ import annotations

from app.driver import get_driver_information
from app.models import StrategyRecommendation, TelemetrySnapshot


def get_strategy_recommendation(
    snapshot: TelemetrySnapshot,
) -> StrategyRecommendation:
    """Return the highest-priority strategy recommendation."""

    driver = get_driver_information()

    # Critical battery
    if snapshot.battery.state_of_charge_pct < 10:
        return StrategyRecommendation(
            code="STR-103",
            priority="CRITICAL",
            title="Emergency Power Saving",
            reason=f"Battery state of charge is critically low ({snapshot.battery.state_of_charge_pct:.1f}%).",
            recommended_action="Reduce speed immediately and maximise solar charging."
        )

    # Driver change
    if driver.distance_km >= 100:
        return StrategyRecommendation(
            code="STR-301",
            priority="HIGH",
            title="Driver Change Required",
            reason=f"The current driver has completed {driver.distance_km:.1f} km.",
            recommended_action="Swap drivers at the next safe opportunity."
        )

    # Battery low
    if snapshot.battery.state_of_charge_pct < 30:
        return StrategyRecommendation(
            code="STR-101",
            priority="MEDIUM",
            title="Reduce Speed",
            reason=f"Battery state of charge is low ({snapshot.battery.state_of_charge_pct:.1f}%).",
            recommended_action="Drive more efficiently to conserve battery power."
        )

    # Motor temperature
    if snapshot.motor.temperature_c > 75:
        return StrategyRecommendation(
            code="STR-203",
            priority="HIGH",
            title="Reduce Motor Load",
            reason=f"Motor temperature is {snapshot.motor.temperature_c:.1f}°C.",
            recommended_action="Reduce acceleration and lower vehicle speed."
        )

    # Positive energy balance
    if snapshot.energy.net_w > 0:
        return StrategyRecommendation(
            code="STR-105",
            priority="LOW",
            title="Positive Energy Balance",
            reason="Solar generation currently exceeds motor power consumption.",
            recommended_action="Maintain the current pace."
        )

    # Default
    return StrategyRecommendation(
        code="STR-001",
        priority="LOW",
        title="Vehicle Operating Normally",
        reason="All monitored vehicle systems are operating within expected limits.",
        recommended_action="Continue the current race strategy."
    )