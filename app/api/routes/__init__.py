"""Route modules — one per resource. Aggregated by app.main."""

from app.api.routes import (
    alerts,
    battery,
    driver,
    strategy,
    energy,
    health,
    location,
    motor,
    safety,
    session,
    solar,
    telemetry,
)

# Order here is the order tags appear in /docs.
ALL_ROUTERS = [
    health.router,
    telemetry.router,
    battery.router,
    driver.router,
    strategy.router,
    solar.router,
    motor.router,
    location.router,
    safety.router,
    energy.router,
    alerts.router,
    session.router,
]
