"""Tests for InMemoryRuleRepository and the default rule set."""

from __future__ import annotations

from app.domain.enums import OrderEvent
from app.domain.rules import BusinessRule
from app.repositories.rule_repository import DEFAULT_RULES, InMemoryRuleRepository


async def test_default_rules_are_loaded_by_event() -> None:
    repo = InMemoryRuleRepository()

    rules = await repo.list_for_event(OrderEvent.DELIVERY_ISSUE)

    assert [r.id for r in rules] == [r.id for r in DEFAULT_RULES]


async def test_list_for_event_filters_by_trigger() -> None:
    repo = InMemoryRuleRepository()

    assert await repo.list_for_event(OrderEvent.PAYMENT_SUCCESSFUL) == []


async def test_save_then_list() -> None:
    repo = InMemoryRuleRepository(rules=[])
    rule = BusinessRule(
        id="r1",
        name="example",
        trigger_event=OrderEvent.ORDER_CANCELLED,
        when={"field": "amount", "op": "gt", "value": 0},
        then=[{"action": "flag_for_review"}],
    )

    await repo.save(rule)

    listed = await repo.list_for_event(OrderEvent.ORDER_CANCELLED)
    assert listed == [rule]


async def test_custom_rules_replace_defaults() -> None:
    repo = InMemoryRuleRepository(rules=[])

    assert await repo.list_for_event(OrderEvent.DELIVERY_ISSUE) == []
