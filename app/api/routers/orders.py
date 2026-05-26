"""Orders router - REST endpoints for the Order aggregate."""

from __future__ import annotations

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, status

from app.api.deps import OrderServiceDep
from app.api.schemas import (
    CreateOrderRequest,
    OrderResponse,
    ProcessEventRequest,
)

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new order in the Pending state.",
)
async def create_order(
    body: CreateOrderRequest,
    service: OrderServiceDep,
) -> OrderResponse:
    order = await service.create_order(
        product_ids=body.product_ids,
        amount=body.amount,
    )
    return OrderResponse.model_validate(order)


@router.post(
    "/{order_id}/events",
    response_model=OrderResponse,
    status_code=status.HTTP_200_OK,
    summary="Apply an event to an existing order, advancing the state machine.",
    responses={
        404: {"description": "Order not found."},
        409: {"description": "Event is not a valid transition from the current state."},
    },
)
async def process_event(
    order_id: UUID,
    body: ProcessEventRequest,
    service: OrderServiceDep,
    idempotency_key: Annotated[str | None, Header(alias="Idempotency-Key")] = None,
) -> OrderResponse:
    order = await service.process_event(
        order_id=order_id,
        event=body.event,
        metadata=body.metadata,
        idempotency_key=idempotency_key,
    )
    return OrderResponse.model_validate(order)


@router.get(
    "",
    response_model=list[OrderResponse],
    status_code=status.HTTP_200_OK,
    summary="List all orders in the system.",
)
async def list_orders(service: OrderServiceDep) -> list[OrderResponse]:
    orders = await service.list_orders()
    return [OrderResponse.model_validate(order) for order in orders]


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    status_code=status.HTTP_200_OK,
    summary="Fetch a single order by id.",
    responses={404: {"description": "Order not found."}},
)
async def get_order(
    order_id: UUID,
    service: OrderServiceDep,
) -> OrderResponse:
    order = await service.get_order(order_id)
    return OrderResponse.model_validate(order)
