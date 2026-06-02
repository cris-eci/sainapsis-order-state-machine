"""Business rule engine - pure domain logic, no I/O.

A *rule* is data, not code: a plain tree of AND / OR / comparisons plus a
list of actions to run when it matches. Anyone can read a rule without
knowing Python:

    {"field": "amount", "op": "gt", "value": 1000}

This module owns the entity (``BusinessRule``), the comparison operators,
the recursive evaluator (``evaluate``), and the fact extraction
(``build_facts``). Loading rules and running actions are I/O and live in
the repository and handler layers - this stays a pure, easily tested core.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.domain.entities import Order
from app.domain.enums import OrderEvent

# Comparison operators, in an explicit table
OPERATORS: dict[str, Callable[[Any, Any], bool]] = {
    "eq": lambda actual, expected: actual == expected,
    "ne": lambda actual, expected: actual != expected,
    "gt": lambda actual, expected: actual > expected,
    "gte": lambda actual, expected: actual >= expected,
    "lt": lambda actual, expected: actual < expected,
    "lte": lambda actual, expected: actual <= expected,
    "in": lambda actual, expected: actual in expected,
}


@dataclass(frozen=True)
class BusinessRule:
    """A data-driven rule: when its condition holds, run its actions.

    ``trigger_event`` scopes the rule to a single event so the engine only
    evaluates the rules relevant to what just happened. ``when`` is a
    condition tree; ``then`` is a list of action descriptors (also data).
    """

    id: str
    name: str
    trigger_event: OrderEvent
    when: dict[str, Any]
    then: list[dict[str, Any]] = field(default_factory=list)


def evaluate(condition: dict[str, Any], facts: dict[str, Any]) -> bool:
    """Return True if ``facts`` satisfy the condition tree.

    Three shapes, checked in order:
      - {"all": [...]}            -> AND: every child must hold
      - {"any": [...]}            -> OR: at least one child must hold
      - {"field", "op", "value"}  -> a leaf comparison

    A leaf whose field is absent from ``facts`` evaluates to False, so a
    rule that references unknown data simply does not match (it never
    raises).
    """
    if "all" in condition:
        return all(evaluate(child, facts) for child in condition["all"])
    if "any" in condition:
        return any(evaluate(child, facts) for child in condition["any"])

    actual = facts.get(condition["field"])
    if actual is None:
        return False
    compare = OPERATORS[condition["op"]]
    return compare(actual, condition["value"])


def build_facts(order: Order, metadata: dict[str, Any]) -> dict[str, Any]:
    """Flatten an order plus the event metadata into the facts a rule reads.

    Event ``metadata`` is merged last so a rule can branch on values the
    caller supplied (country, risk score, reason, ...) alongside the
    order's own attributes.
    """
    return {
        "amount": order.amount,
        "state": order.state.value,
        "product_count": len(order.product_ids),
        "product_ids": list(order.product_ids),
        **metadata,
    }
