"""Tests for DynamoDBRuleRepository against a moto server."""

from __future__ import annotations

import aioboto3

from app.domain.enums import OrderEvent
from app.domain.rules import BusinessRule
from app.repositories.dynamodb.rule_repository import DynamoDBRuleRepository
from tests.unit.repositories.dynamodb.conftest import RULES_TABLE, TRIGGER_EVENT_INDEX


def _repo(session: aioboto3.Session, endpoint: str) -> DynamoDBRuleRepository:
    return DynamoDBRuleRepository(
        table_name=RULES_TABLE,
        session=session,
        endpoint_url=endpoint,
        trigger_event_index=TRIGGER_EVENT_INDEX,
    )


def _rule() -> BusinessRule:
    return BusinessRule(
        id="high-value-delivery-issue",
        name="A delivery issue on a high-value order needs human review",
        trigger_event=OrderEvent.DELIVERY_ISSUE,
        when={
            "all": [
                {"field": "amount", "op": "gt", "value": 1000},
                {"any": [{"field": "product_count", "op": "gte", "value": 3}]},
            ]
        },
        then=[{"action": "create_ticket", "reason": "high_value_delivery_issue"}],
    )


async def test_save_and_list_by_event(aws_endpoint: str, session: aioboto3.Session) -> None:
    repo = _repo(session, aws_endpoint)
    rule = _rule()

    await repo.save(rule)
    listed = await repo.list_for_event(OrderEvent.DELIVERY_ISSUE)

    assert len(listed) == 1
    loaded = listed[0]
    assert loaded.id == rule.id
    assert loaded.trigger_event == OrderEvent.DELIVERY_ISSUE
    # numbers round-trip through Decimal back to float
    assert loaded.when["all"][0]["value"] == 1000
    assert loaded.then[0]["reason"] == "high_value_delivery_issue"


async def test_list_for_event_filters(aws_endpoint: str, session: aioboto3.Session) -> None:
    repo = _repo(session, aws_endpoint)
    await repo.save(_rule())

    assert await repo.list_for_event(OrderEvent.PAYMENT_SUCCESSFUL) == []
