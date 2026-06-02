"""Tests for the PaymentFailed → support ticket handler."""

from __future__ import annotations

import pytest

from app.domain.entities import Order
from app.domain.enums import OrderEvent
from app.handlers import EVENT_HANDLERS
from app.handlers.payment_failed_handler import (
    create_support_ticket_for_high_value_failure,
)
from app.handlers.registry import HandlerContext
from app.repositories.support_ticket_repository import InMemorySupportTicketRepository


@pytest.fixture
def tickets() -> InMemorySupportTicketRepository:
    return InMemorySupportTicketRepository()


@pytest.fixture
def context(tickets: InMemorySupportTicketRepository) -> HandlerContext:
    return HandlerContext(support_tickets=tickets)


async def test_creates_ticket_when_amount_above_threshold(
    context: HandlerContext, tickets: InMemorySupportTicketRepository
) -> None:
    order = Order.create(product_ids=["sku-1"], amount=1500.0)

    await create_support_ticket_for_high_value_failure(order, {}, context)

    saved = await tickets.list_for_order(order.id)
    assert len(saved) == 1
    assert saved[0].reason == "high_value_payment_failed"
    assert saved[0].metadata["amount"] == 1500.0


async def test_no_ticket_when_amount_at_threshold(
    context: HandlerContext, tickets: InMemorySupportTicketRepository
) -> None:
    """Spec says 'greater than $1000' — strict inequality, $1000 exact does NOT trigger."""
    order = Order.create(product_ids=["sku-1"], amount=1000.0)

    await create_support_ticket_for_high_value_failure(order, {}, context)

    assert await tickets.list_for_order(order.id) == []


async def test_no_ticket_when_amount_below_threshold(
    context: HandlerContext, tickets: InMemorySupportTicketRepository
) -> None:
    order = Order.create(product_ids=["sku-1"], amount=500.0)

    await create_support_ticket_for_high_value_failure(order, {}, context)

    assert await tickets.list_for_order(order.id) == []


async def test_event_metadata_merged_into_ticket(
    context: HandlerContext, tickets: InMemorySupportTicketRepository
) -> None:
    order = Order.create(product_ids=["sku-1"], amount=2000.0)

    await create_support_ticket_for_high_value_failure(
        order, {"gateway_error": "DECLINED"}, context
    )

    saved = await tickets.list_for_order(order.id)
    assert saved[0].metadata == {"amount": 2000.0, "gateway_error": "DECLINED"}


def test_payment_failed_is_wired_to_the_ticket_handler() -> None:
    """The composition root must route PaymentFailed to the ticket handler."""
    assert create_support_ticket_for_high_value_failure in EVENT_HANDLERS[OrderEvent.PAYMENT_FAILED]
