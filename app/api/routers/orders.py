"""Orders router - REST endpoints for the Order aggregate."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import get_order_service
from app.api.schemas import CreateOrderRequest, OrderResponse
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["orders"])

OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]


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
