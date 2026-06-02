"""Tests for the pure rule engine core: operators, evaluate, build_facts."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from app.domain.entities import Order
from app.domain.enums import OrderState
from app.domain.rules import build_facts, evaluate


def _order(amount: float = 1500.0, product_ids: list[str] | None = None) -> Order:
    now = datetime.now(UTC)
    return Order(
        id=uuid4(),
        state=OrderState.DELIVERED,
        product_ids=product_ids if product_ids is not None else ["p1"],
        amount=amount,
        created_at=now,
        updated_at=now,
        version=1,
        events=[],
    )


def test_leaf_operators() -> None:
    facts = {"amount": 1500}
    assert evaluate({"field": "amount", "op": "gt", "value": 1000}, facts) is True
    assert evaluate({"field": "amount", "op": "lt", "value": 1000}, facts) is False
    assert evaluate({"field": "amount", "op": "gte", "value": 1500}, facts) is True
    assert evaluate({"field": "amount", "op": "eq", "value": 1500}, facts) is True
    assert evaluate({"field": "amount", "op": "ne", "value": 1}, facts) is True


def test_in_operator() -> None:
    facts = {"state": "Delivered"}
    condition = {"field": "state", "op": "in", "value": ["Shipped", "Delivered"]}
    assert evaluate(condition, facts) is True


def test_and_requires_all_children() -> None:
    condition = {
        "all": [
            {"field": "amount", "op": "gt", "value": 1000},
            {"field": "country", "op": "ne", "value": "US"},
        ]
    }
    assert evaluate(condition, {"amount": 1500, "country": "BR"}) is True
    assert evaluate(condition, {"amount": 1500, "country": "US"}) is False


def test_or_requires_one_child() -> None:
    condition = {
        "any": [
            {"field": "country", "op": "ne", "value": "US"},
            {"field": "risk_score", "op": "gte", "value": 80},
        ]
    }
    assert evaluate(condition, {"country": "US", "risk_score": 90}) is True
    assert evaluate(condition, {"country": "US", "risk_score": 10}) is False


def test_nested_and_or() -> None:
    condition = {
        "all": [
            {"field": "amount", "op": "gt", "value": 1000},
            {
                "any": [
                    {"field": "product_count", "op": "gte", "value": 3},
                    {"field": "priority", "op": "eq", "value": "high"},
                ]
            },
        ]
    }
    assert evaluate(condition, {"amount": 1500, "product_count": 1, "priority": "high"}) is True
    assert evaluate(condition, {"amount": 1500, "product_count": 5, "priority": "low"}) is True
    assert evaluate(condition, {"amount": 1500, "product_count": 1, "priority": "low"}) is False


def test_missing_field_evaluates_false() -> None:
    assert evaluate({"field": "country", "op": "eq", "value": "US"}, {}) is False


def test_build_facts_flattens_order_and_metadata() -> None:
    order = _order(amount=1500.0, product_ids=["a", "b", "c"])
    facts = build_facts(order, {"country": "BR", "priority": "high"})

    assert facts["amount"] == 1500.0
    assert facts["state"] == "Delivered"
    assert facts["product_count"] == 3
    assert facts["country"] == "BR"
    assert facts["priority"] == "high"
