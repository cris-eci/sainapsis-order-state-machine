"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI

from app.api.routers import health, orders


def create_app() -> FastAPI:
    """Build and return the FastAPI app with all routers mounted."""
    app = FastAPI(
        title="Sainapsis Order State Machine",
        version="0.3.0",
        description="REST API for the order processing state machine.",
    )
    app.include_router(health.router)
    app.include_router(orders.router)
    return app


app = create_app()
