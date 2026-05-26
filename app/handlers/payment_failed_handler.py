"""Handler: create a support ticket when a high-value payment fails.

Implements the spec example: "when a payment fails AND the order amount
is greater than $1,000, create a support ticket".
"""

from __future__ import annotations

from typing import Any

from app.domain.entities import Order
from app.domain.enums import OrderEvent
from app.handlers.registry import HandlerContext, on
from app.observability import MetricUnit, logger, metrics
from app.repositories.support_ticket_repository import SupportTicket

HIGH_VALUE_THRESHOLD = 1000.0


@on(OrderEvent.PAYMENT_FAILED)
async def create_support_ticket_for_high_value_failure(
    order: Order,
    metadata: dict[str, Any],
    context: HandlerContext,
) -> None:
    """If the failed payment was for more than ``$1000``, file a ticket."""
    if order.amount <= HIGH_VALUE_THRESHOLD:
        return

    ticket = SupportTicket(
        order_id=order.id,
        reason="high_value_payment_failed",
        metadata={"amount": order.amount, **metadata},
    )
    await context.support_tickets.save(ticket)

    logger.info(
        "support_ticket_created",
        extra={
            "ticket_id": str(ticket.id),
            "order_id": str(order.id),
            "reason": ticket.reason,
            "amount": order.amount,
        },
    )
    metrics.add_metric(name="SupportTicketsCreated", unit=MetricUnit.Count, value=1)
