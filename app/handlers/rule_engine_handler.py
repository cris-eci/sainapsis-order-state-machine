"""Handler: the data-driven business rule engine.

Generalizes the hard-coded ``payment_failed_handler``. Instead of one rule
written in Python, this handler loads the rules for the event that just
occurred, evaluates each one against the order, and runs the actions of
those that match. The rules live in a repository (DynamoDB in production),
so adding or changing a rule needs no code change or deploy.

Actions are themselves data, dispatched through an explicit ``ACTIONS``
table - the same registry-as-data pattern as ``EVENT_HANDLERS``.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from app.domain.entities import Order
from app.domain.rules import build_facts, evaluate
from app.handlers.registry import HandlerContext
from app.observability import MetricUnit, logger, metrics
from app.repositories.support_ticket_repository import SupportTicket

ActionFn = Callable[[Order, dict[str, Any], dict[str, Any], HandlerContext], Awaitable[None]]


async def _create_ticket(
    order: Order,
    action: dict[str, Any],
    metadata: dict[str, Any],
    context: HandlerContext,
) -> None:
    """Action: file a support ticket for an order that needs human attention."""
    ticket = SupportTicket(
        order_id=order.id,
        reason=action.get("reason", "rule_triggered"),
        metadata={
            "amount": order.amount,
            "priority": action.get("priority", "normal"),
            **metadata,
        },
    )
    await context.support_tickets.save(ticket)
    logger.info(
        "rule_ticket_created",
        extra={
            "ticket_id": str(ticket.id),
            "order_id": str(order.id),
            "reason": ticket.reason,
        },
    )
    metrics.add_metric(name="SupportTicketsCreated", unit=MetricUnit.Count, value=1)


async def _flag_for_review(
    order: Order,
    action: dict[str, Any],
    metadata: dict[str, Any],
    context: HandlerContext,
) -> None:
    """Action: emit a flag/metric so the order surfaces for manual review."""
    logger.info(
        "rule_flag_for_review",
        extra={"order_id": str(order.id), "severity": action.get("severity", "normal")},
    )
    metrics.add_metric(name="OrdersFlaggedForReview", unit=MetricUnit.Count, value=1)


ACTIONS: dict[str, ActionFn] = {
    "create_ticket": _create_ticket,
    "flag_for_review": _flag_for_review,
}


async def rule_engine_handler(
    order: Order,
    metadata: dict[str, Any],
    context: HandlerContext,
) -> None:
    """Evaluate the rules for the event that just occurred and run their actions."""
    if context.rules is None or not order.events:
        return

    event = order.events[-1].event
    rules = await context.rules.list_for_event(event)
    if not rules:
        return

    facts = build_facts(order, metadata)
    for rule in rules:
        if not evaluate(rule.when, facts):
            continue
        logger.info(
            "rule_matched",
            extra={"rule_id": rule.id, "order_id": str(order.id), "event": event.value},
        )
        for action in rule.then:
            run_action = ACTIONS.get(action["action"])
            if run_action is None:
                logger.warning("rule_unknown_action", extra={"action": action.get("action")})
                continue
            await run_action(order, action, metadata, context)
