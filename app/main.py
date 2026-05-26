"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI

from app.api.exception_handlers import (
    concurrency_error_handler,
    invalid_transition_handler,
    order_not_found_handler,
)
from app.api.routers import health, orders
from app.domain.exceptions import (
    ConcurrencyError,
    InvalidTransitionError,
    OrderNotFoundError,
)


def create_app() -> FastAPI:
    """Build and return the FastAPI app with all routers mounted."""
    app = FastAPI(
        title="Sainapsis Order State Machine",
        version="0.3.0",
        description="REST API for the order processing state machine.",
    )
    app.include_router(health.router)
    app.include_router(orders.router)

    app.add_exception_handler(OrderNotFoundError, order_not_found_handler)  # type: ignore[arg-type]
    app.add_exception_handler(InvalidTransitionError, invalid_transition_handler)  # type: ignore[arg-type]
    app.add_exception_handler(ConcurrencyError, concurrency_error_handler)  # type: ignore[arg-type]

    return app


app = create_app()
