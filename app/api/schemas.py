"""Pydantic schemas — the API's public contract.

These are intentionally separate from the domain dataclasses. Schemas
shape requests/responses and can evolve independently of the internal
representation (renames, computed fields, omitted fields for security). DTOs.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.enums import OrderEvent, OrderState


class CreateOrderRequest(BaseModel):
    """Request body for ``POST /orders``."""

    product_ids: list[str] = Field(min_length=1, description="Non-empty list of SKUs.")
    amount: float = Field(gt=0, description="Order total in dollars; must be positive.")


class OrderEventLogResponse(BaseModel):
    """One entry of the order's append-only event log."""

    model_config = ConfigDict(from_attributes=True)

    event: OrderEvent
    from_state: OrderState
    to_state: OrderState
    occurred_at: datetime
    metadata: dict[str, Any]


class OrderResponse(BaseModel):
    """Public projection of an Order."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    state: OrderState
    product_ids: list[str]
    amount: float
    version: int
    created_at: datetime
    updated_at: datetime
    events: list[OrderEventLogResponse]


class ProcessEventRequest(BaseModel):
    """Request body for ``POST /orders/{id}/events``."""

    event: OrderEvent
    metadata: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    """Standard error body returned by the global exception handlers."""

    error: str = Field(description="Machine-readable error code.")
    message: str = Field(description="Human-readable explanation.")
    details: dict[str, Any] = Field(
        default_factory=dict,
        description="Structured context (state, event, etc.).",
    )
