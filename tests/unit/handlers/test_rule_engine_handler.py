"""Tests for the data-driven rule engine handler.

Exercises the full handler path with in-memory collaborators: load rules
for the event, evaluate against the order, run the matching actions.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from app.domain.entities import Order, OrderEventLog
from app.domain.enums import OrderEvent, OrderState
from app.domain.rules import BusinessRule
from app.handlers.registry import HandlerContext
from app.handlers.rule_engine_handler import rule_engine_handler
from app.repositories.rule_repository import InMemoryRuleRepository
from app.repositories.support_ticket_repository import InMemorySupportTicketRepository


def _order_with_event(
    event: OrderEvent,
    amount: float = 1500.0,
    product_ids: list[str] | None = None,
) -> Order:
    now = datetime.now(UTC)
    order = Order(
        id=uuid4(),
        state=OrderState.DELIVERED,
        product_ids=product_ids if product_ids is not None else ["a", "b", "c"],
        amount=amount,
        created_at=now,
        updated_at=now,
        version=1,
        events=[],
    )
    order.events.append(
        OrderEventLog(
            event=event,
            from_state=OrderState.DELIVERED,
            to_state=OrderState.DELIVERED,
            occurred_at=now,
            metadata={},
        )
    )
    return order


def _context(
    tickets: InMemorySupportTicketRepository,
    rules: InMemoryRuleRepository | None = None,
) -> HandlerContext:
    return HandlerContext(
        support_tickets=tickets,
        rules=rules if rules is not None else InMemoryRuleRepository(),
    )


async def test_matching_rule_creates_ticket() -> None:
    tickets = InMemorySupportTicketRepository()
    order = _order_with_event(OrderEvent.DELIVERY_ISSUE, amount=1500.0, product_ids=["a", "b", "c"])

    await rule_engine_handler(order, {}, _context(tickets))

    saved = await tickets.list_for_order(order.id)
    assert len(saved) == 1
    assert saved[0].reason == "high_value_delivery_issue"


async def test_or_branch_matches_via_metadata_priority() -> None:
    tickets = InMemorySupportTicketRepository()
    order = _order_with_event(OrderEvent.DELIVERY_ISSUE, amount=1500.0, product_ids=["only-one"])

    await rule_engine_handler(order, {"priority": "high"}, _context(tickets))

    assert len(await tickets.list_for_order(order.id)) == 1


async def test_low_amount_does_not_match() -> None:
    tickets = InMemorySupportTicketRepository()
    order = _order_with_event(OrderEvent.DELIVERY_ISSUE, amount=10.0, product_ids=["a", "b", "c"])

    await rule_engine_handler(order, {}, _context(tickets))

    assert await tickets.list_for_order(order.id) == []


async def test_event_without_rules_is_noop() -> None:
    tickets = InMemorySupportTicketRepository()
    order = _order_with_event(OrderEvent.PAYMENT_SUCCESSFUL, amount=1500.0)

    await rule_engine_handler(order, {}, _context(tickets))

    assert await tickets.list_for_order(order.id) == []


async def test_disabled_engine_is_noop() -> None:
    tickets = InMemorySupportTicketRepository()
    order = _order_with_event(OrderEvent.DELIVERY_ISSUE, amount=1500.0)
    context = HandlerContext(support_tickets=tickets, rules=None)

    await rule_engine_handler(order, {}, context)

    assert await tickets.list_for_order(order.id) == []


async def test_no_events_is_noop() -> None:
    tickets = InMemorySupportTicketRepository()
    now = datetime.now(UTC)
    order = Order(
        id=uuid4(),
        state=OrderState.DELIVERED,
        product_ids=["a", "b", "c"],
        amount=1500.0,
        created_at=now,
        updated_at=now,
        version=0,
        events=[],
    )

    await rule_engine_handler(order, {}, _context(tickets))

    assert await tickets.list_for_order(order.id) == []


async def test_unknown_action_is_skipped_without_error() -> None:
    tickets = InMemorySupportTicketRepository()
    rules = InMemoryRuleRepository(
        rules=[
            BusinessRule(
                id="weird",
                name="unknown action",
                trigger_event=OrderEvent.DELIVERY_ISSUE,
                when={"field": "amount", "op": "gt", "value": 0},
                then=[{"action": "does_not_exist"}],
            )
        ]
    )
    order = _order_with_event(OrderEvent.DELIVERY_ISSUE, amount=1500.0)

    await rule_engine_handler(order, {}, _context(tickets, rules))

    assert await tickets.list_for_order(order.id) == []
