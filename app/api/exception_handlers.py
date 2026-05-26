"""Global exception handlers — translate domain errors to HTTP responses.
Registered on the FastAPI app at startup. Each handler returns a
JSONResponse following the ErrorResponse schema so clients get a
consistent error shape regardless of which exception was raised.
"""

from __future__ import annotations

from fastapi import Request, status
from fastapi.responses import JSONResponse

from app.domain.exceptions import (
    ConcurrencyError,
    InvalidTransitionError,
    OrderNotFoundError,
)


async def order_not_found_handler(_request: Request, exc: OrderNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            "error": "order_not_found",
            "message": f"Order {exc.order_id} does not exist.",
            "details": {"order_id": str(exc.order_id)},
        },
    )


async def invalid_transition_handler(
    _request: Request, exc: InvalidTransitionError
) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "error": "invalid_transition",
            "message": (f"Event {exc.event.value!r} is not valid from state {exc.state.value!r}."),
            "details": {
                "state": exc.state.value,
                "event": exc.event.value,
            },
        },
    )


async def concurrency_error_handler(_request: Request, exc: ConcurrencyError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={
            "error": "concurrency_conflict",
            "message": "The order was modified concurrently; retry the request.",
            "details": {
                "order_id": str(exc.order_id),
                "expected_version": exc.expected_version,
                "actual_version": exc.actual_version,
            },
        },
    )
