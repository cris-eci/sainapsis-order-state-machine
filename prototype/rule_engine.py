"""rule_engine.py - prototype of a data-driven business-rule engine.

Standalone on purpose: it does not touch the order service, DynamoDB, or
the handler dispatch. It shows the *core* of a dynamic rule engine so the
design can be defended without wiring it into the assessment.

Rules are DATA (plain dicts), not code. Anyone can read a rule without
knowing Python:

    {"field": "amount", "op": "gt", "value": 1000}
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

# --------------------------------------------------------------------------
# 1. Conditions: a tree of AND / OR / leaf comparisons.
# --------------------------------------------------------------------------

  # Comparison operators, in an explicit table.
OPERATORS: dict[str, Callable[[Any, Any], bool]] = {
    "eq": lambda actual, expected: actual == expected,
    "ne": lambda actual, expected: actual != expected,
    "gt": lambda actual, expected: actual > expected,
    "gte": lambda actual, expected: actual >= expected,
    "lt": lambda actual, expected: actual < expected,
    "lte": lambda actual, expected: actual <= expected,
    "in": lambda actual, expected: actual in expected,
}


def evaluate(condition: dict[str, Any], facts: dict[str, Any]) -> bool:
    """Return True if the order facts satisfy the condition tree.
    Three shapes, checked in order:
      - {"all": [...]}            -> AND: every child must hold
      - {"any": [...]}            -> OR: at least one child must hold
      - {"field", "op", "value"}  -> a leaf comparison
    """
    if "all" in condition:
        return all(evaluate(child, facts) for child in condition["all"])
    if "any" in condition:
        return any(evaluate(child, facts) for child in condition["any"])
    actual = facts.get(condition["field"])
    compare = OPERATORS[condition["op"]]
    return compare(actual, condition["value"])


# --------------------------------------------------------------------------
# 2. Actions: also data. A rule names actions; an explicit table runs them.
# --------------------------------------------------------------------------


class Effects:
    """Collects the side effects a rule run would produce.

    In the real app these calls would hit the ticket repository or mutate
    the order; here we just record them so the prototype stays runnable
    and easy to assert on.
    """

    def __init__(self) -> None:
        self.tickets: list[dict[str, Any]] = []
        self.fees: list[dict[str, Any]] = []


def create_ticket(order: dict[str, Any], action: dict[str, Any], effects: Effects) -> None:
    effects.tickets.append({"order_id": order["id"], "priority": action["priority"]})


def add_fee(order: dict[str, Any], action: dict[str, Any], effects: Effects) -> None:
    effects.fees.append({"kind": action["kind"], "amount": action["amount"]})


ACTIONS: dict[str, Callable[[dict[str, Any], dict[str, Any], Effects], None]] = {
    "create_ticket": create_ticket,
    "add_fee": add_fee,
}


# --------------------------------------------------------------------------
# 3. The engine: evaluate each rule, run the actions of those that match.
# --------------------------------------------------------------------------


def apply_rules(
    rules: list[dict[str, Any]],
    order: dict[str, Any],
    facts: dict[str, Any],
    effects: Effects,
) -> None:
    """Run every rule whose condition matches the facts."""
    for rule in rules:
        if evaluate(rule["when"], facts):
            for action in rule["then"]:
                ACTIONS[action["action"]](order, action, effects)


# --------------------------------------------------------------------------
# 4. Example rules - this is the DATA that would live in DynamoDB.
# --------------------------------------------------------------------------

RULES: list[dict[str, Any]] = [
    {
        "name": "high-value-international-needs-review",
        "when": {
            "all": [
                {"field": "amount", "op": "gt", "value": 1000},
                {
                    "any": [
                        {"field": "country", "op": "ne", "value": "US"},
                        {"field": "risk_score", "op": "gte", "value": 80},
                    ]
                },
            ]
        },
        "then": [
            {"action": "create_ticket", "priority": "high"},
            {"action": "add_fee", "kind": "manual_review", "amount": 25},
        ],
    },
]


def _demo() -> None:
    order = {"id": "order-123"}
    facts = {"amount": 1500, "country": "BR", "risk_score": 40}
    effects = Effects()
    apply_rules(RULES, order, facts, effects)
    print("tickets:", effects.tickets)
    print("fees:   ", effects.fees)
    assert effects.tickets == [{"order_id": "order-123", "priority": "high"}]
    assert effects.fees == [{"kind": "manual_review", "amount": 25}]
    print("OK - rule matched and produced the expected effects.")


if __name__ == "__main__":
    _demo()
