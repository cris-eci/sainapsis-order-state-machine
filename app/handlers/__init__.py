"""Handler wiring and dispatch - the composition root for event side effects.

Event handlers are plain async functions. ``EVENT_HANDLERS`` maps each event
to the handlers that run after an order is persisted in its new state. It is
deliberately a plain dict wired in one place: adding a business rule means
writing a handler and adding it here - no decorators, no global registry, no
import-time magic.
"""

from __future__ import annotations

from typing import Any

from app.domain.entities import Order
from app.domain.enums import OrderEvent
from app.handlers.payment_failed_handler import (
    create_support_ticket_for_high_value_failure,
)
from app.handlers.registry import Handler, HandlerContext
from app.handlers.rule_engine_handler import rule_engine_handler

EVENT_HANDLERS: dict[OrderEvent, list[Handler]] = {
    OrderEvent.PAYMENT_FAILED: [create_support_ticket_for_high_value_failure],
    OrderEvent.DELIVERY_ISSUE: [rule_engine_handler],
}


async def dispatch(
    event: OrderEvent,
    order: Order,
    metadata: dict[str, Any],
    context: HandlerContext,
    handlers: dict[OrderEvent, list[Handler]] = EVENT_HANDLERS,
) -> None:
    """Run every handler wired to ``event``, in declaration order.

    ``handlers`` defaults to the production wiring; tests pass their own map
    to stay fully isolated from it - no global state to reset.
    """
    for handler in handlers.get(event, ()):
        await handler(order, metadata, context)


__all__ = ["EVENT_HANDLERS", "HandlerContext", "dispatch"]
