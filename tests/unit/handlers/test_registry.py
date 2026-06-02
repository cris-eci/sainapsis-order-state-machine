"""Tests for handler dispatch.

Dispatch takes an explicit handlers map, so these tests never touch global
state — each one passes the exact wiring it wants to exercise.
"""

from __future__ import annotations

from typing import Any

import pytest

from app.domain.entities import Order
from app.domain.enums import OrderEvent
from app.handlers import dispatch
from app.handlers.registry import Handler, HandlerContext


@pytest.fixture
def order() -> Order:
    return Order.create(product_ids=["sku-1"], amount=50.0)


@pytest.fixture
def context() -> HandlerContext:
    return HandlerContext(support_tickets=None)


async def test_dispatch_calls_handler_for_event(order: Order, context: HandlerContext) -> None:
    calls: list[Order] = []

    async def handler(o: Order, _m: dict[str, Any], _c: HandlerContext) -> None:
        calls.append(o)

    handlers: dict[OrderEvent, list[Handler]] = {OrderEvent.PAYMENT_SUCCESSFUL: [handler]}

    await dispatch(OrderEvent.PAYMENT_SUCCESSFUL, order, {}, context, handlers=handlers)

    assert calls == [order]


async def test_dispatch_with_no_handlers_is_noop(order: Order, context: HandlerContext) -> None:
    await dispatch(OrderEvent.PAYMENT_SUCCESSFUL, order, {}, context, handlers={})
    # No exception = pass.


async def test_multiple_handlers_for_same_event_all_called(
    order: Order, context: HandlerContext
) -> None:
    calls: list[str] = []

    async def first(_o: Order, _m: dict[str, Any], _c: HandlerContext) -> None:
        calls.append("first")

    async def second(_o: Order, _m: dict[str, Any], _c: HandlerContext) -> None:
        calls.append("second")

    handlers: dict[OrderEvent, list[Handler]] = {OrderEvent.PAYMENT_FAILED: [first, second]}

    await dispatch(OrderEvent.PAYMENT_FAILED, order, {}, context, handlers=handlers)

    assert calls == ["first", "second"]


async def test_handler_receives_metadata(order: Order, context: HandlerContext) -> None:
    received: list[dict[str, Any]] = []

    async def handler(_o: Order, m: dict[str, Any], _c: HandlerContext) -> None:
        received.append(m)

    handlers: dict[OrderEvent, list[Handler]] = {OrderEvent.PAYMENT_FAILED: [handler]}

    await dispatch(
        OrderEvent.PAYMENT_FAILED,
        order,
        {"code": "INSUFFICIENT_FUNDS"},
        context,
        handlers=handlers,
    )

    assert received == [{"code": "INSUFFICIENT_FUNDS"}]


async def test_handler_only_fires_for_its_event(order: Order, context: HandlerContext) -> None:
    calls: list[OrderEvent] = []

    async def handler(_o: Order, _m: dict[str, Any], _c: HandlerContext) -> None:
        calls.append(OrderEvent.PAYMENT_FAILED)

    handlers: dict[OrderEvent, list[Handler]] = {OrderEvent.PAYMENT_FAILED: [handler]}

    await dispatch(OrderEvent.PAYMENT_SUCCESSFUL, order, {}, context, handlers=handlers)

    assert calls == []
