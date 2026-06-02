"""Serialization helpers between domain entities and DynamoDB items.

DynamoDB items are plain dicts of primitives (string, number, list, map).
Domain entities are dataclasses with UUIDs, datetimes, enums, and nested
event logs. These helpers bridge the two without leaking either
representation into the other layer.

Floats are converted to ``Decimal`` because DynamoDB rejects float types
(precision concerns). On the way back, Decimals are converted to floats
for use in the domain layer, which treats ``amount`` as a float.
"""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from app.domain.entities import Order, OrderEventLog
from app.domain.enums import OrderEvent, OrderState
from app.domain.rules import BusinessRule
from app.repositories.support_ticket_repository import SupportTicket


def _to_decimal(value: float) -> Decimal:
    """DynamoDB rejects float; wrap as Decimal preserving str representation."""
    return Decimal(str(value))


def _decimal_to_float(value: Any) -> float:
    """DynamoDB returns Decimal for numbers; cast back to float for the domain."""
    return float(value)


def _to_dynamodb_value(value: Any) -> Any:
    """Recursively convert Python values into DynamoDB-safe primitives."""
    if isinstance(value, float):
        return _to_decimal(value)
    if isinstance(value, dict):
        return {k: _to_dynamodb_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_to_dynamodb_value(v) for v in value]
    return value


def _from_dynamodb_value(value: Any) -> Any:
    """Recursively convert DynamoDB values back into API/domain-friendly values."""
    if isinstance(value, Decimal):
        return _decimal_to_float(value)
    if isinstance(value, dict):
        return {k: _from_dynamodb_value(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_from_dynamodb_value(v) for v in value]
    return value


def _event_log_to_item(event_log: OrderEventLog) -> dict[str, Any]:
    return {
        "event": event_log.event.value,
        "from_state": event_log.from_state.value,
        "to_state": event_log.to_state.value,
        "occurred_at": event_log.occurred_at.isoformat(),
        "metadata": _to_dynamodb_value(event_log.metadata),
    }


def _event_log_from_item(item: dict[str, Any]) -> OrderEventLog:
    return OrderEventLog(
        event=OrderEvent(item["event"]),
        from_state=OrderState(item["from_state"]),
        to_state=OrderState(item["to_state"]),
        occurred_at=datetime.fromisoformat(item["occurred_at"]),
        metadata=dict(_from_dynamodb_value(item.get("metadata") or {})),
    )


def order_to_item(order: Order) -> dict[str, Any]:
    """Serialize an ``Order`` into a DynamoDB item."""
    return {
        "id": str(order.id),
        "state": order.state.value,
        "product_ids": list(order.product_ids),
        "amount": _to_decimal(order.amount),
        "version": order.version,
        "created_at": order.created_at.isoformat(),
        "updated_at": order.updated_at.isoformat(),
        "events": [_event_log_to_item(e) for e in order.events],
    }


def order_from_item(item: dict[str, Any]) -> Order:
    """Reconstruct an ``Order`` from a DynamoDB item."""
    return Order(
        id=UUID(item["id"]),
        state=OrderState(item["state"]),
        product_ids=list(item["product_ids"]),
        amount=_decimal_to_float(item["amount"]),
        version=int(item["version"]),
        created_at=datetime.fromisoformat(item["created_at"]),
        updated_at=datetime.fromisoformat(item["updated_at"]),
        events=[_event_log_from_item(e) for e in item.get("events", [])],
    )


def ticket_to_item(ticket: SupportTicket) -> dict[str, Any]:
    return {
        "id": str(ticket.id),
        "order_id": str(ticket.order_id),
        "reason": ticket.reason,
        "metadata": _to_dynamodb_value(ticket.metadata),
        "created_at": ticket.created_at.isoformat(),
    }


def ticket_from_item(item: dict[str, Any]) -> SupportTicket:
    return SupportTicket(
        id=UUID(item["id"]),
        order_id=UUID(item["order_id"]),
        reason=item["reason"],
        metadata=dict(_from_dynamodb_value(item.get("metadata") or {})),
        created_at=datetime.fromisoformat(item["created_at"]),
    )


def rule_to_item(rule: BusinessRule) -> dict[str, Any]:
    """Serialize a ``BusinessRule`` into a DynamoDB item.

    The ``when`` tree and ``then`` actions are nested maps/lists; numbers
    inside them are converted to Decimal so DynamoDB accepts them.
    """
    return {
        "id": rule.id,
        "name": rule.name,
        "trigger_event": rule.trigger_event.value,
        "when": _to_dynamodb_value(rule.when),
        "then": _to_dynamodb_value(rule.then),
    }


def rule_from_item(item: dict[str, Any]) -> BusinessRule:
    """Reconstruct a ``BusinessRule`` from a DynamoDB item."""
    return BusinessRule(
        id=item["id"],
        name=item["name"],
        trigger_event=OrderEvent(item["trigger_event"]),
        when=dict(_from_dynamodb_value(item["when"])),
        then=list(_from_dynamodb_value(item["then"])),
    )
