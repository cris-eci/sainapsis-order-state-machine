"""Tests for the handler registry mechanics."""

from __future__ import annotations

from typing import Any

import pytest

from app.domain.entities import Order
from app.domain.enums import OrderEvent
from app.handlers.registry import HandlerContext, dispatch, on


@pytest.fixture
def order() -> Order:
    return Order.create(product_ids=["sku-1"], amount=50.0)


@pytest.fixture
def context() -> HandlerContext:
    return HandlerContext(support_tickets=None)


async def test_handler_registered_with_decorator_is_called(
    order: Order, context: HandlerContext
) -> None:
    calls: list[Order] = []

    @on(OrderEvent.PAYMENT_SUCCESSFUL)
    async def handler(o: Order, _m: dict[str, Any], _c: HandlerContext) -> None:
        calls.append(o)

    await dispatch(OrderEvent.PAYMENT_SUCCESSFUL, order, {}, context)

    assert calls == [order]


async def test_dispatch_with_no_handlers_is_noop(order: Order, context: HandlerContext) -> None:
    await dispatch(OrderEvent.PAYMENT_SUCCESSFUL, order, {}, context)
    # No exception = pass.


async def test_multiple_handlers_for_same_event_all_called(
    order: Order, context: HandlerContext
) -> None:
    calls: list[str] = []

    @on(OrderEvent.PAYMENT_FAILED)
    async def first(o: Order, _m: dict[str, Any], _c: HandlerContext) -> None:
        calls.append("first")

    @on(OrderEvent.PAYMENT_FAILED)
    async def second(o: Order, _m: dict[str, Any], _c: HandlerContext) -> None:
        calls.append("second")

    await dispatch(OrderEvent.PAYMENT_FAILED, order, {}, context)

    assert calls == ["first", "second"]


async def test_handler_receives_metadata(order: Order, context: HandlerContext) -> None:
    received: list[dict[str, Any]] = []

    @on(OrderEvent.PAYMENT_FAILED)
    async def handler(_o: Order, m: dict[str, Any], _c: HandlerContext) -> None:
        received.append(m)

    await dispatch(OrderEvent.PAYMENT_FAILED, order, {"code": "INSUFFICIENT_FUNDS"}, context)

    assert received == [{"code": "INSUFFICIENT_FUNDS"}]


async def test_handler_only_fires_for_its_event(order: Order, context: HandlerContext) -> None:
    calls: list[OrderEvent] = []

    @on(OrderEvent.PAYMENT_FAILED)
    async def handler(_o: Order, _m: dict[str, Any], _c: HandlerContext) -> None:
        calls.append(OrderEvent.PAYMENT_FAILED)

    await dispatch(OrderEvent.PAYMENT_SUCCESSFUL, order, {}, context)

    assert calls == []
