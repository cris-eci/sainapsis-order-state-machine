"""DynamoDB implementation of RuleRepository.

The table is keyed by rule ``id`` and has a global secondary index on
``trigger_event`` so ``list_for_event`` is an efficient query instead of a
full scan.
"""

from __future__ import annotations

import aioboto3
from boto3.dynamodb.conditions import Key

from app.domain.enums import OrderEvent
from app.domain.rules import BusinessRule
from app.repositories.dynamodb.serialization import rule_from_item, rule_to_item
from app.repositories.rule_repository import RuleRepository


class DynamoDBRuleRepository(RuleRepository):
    """RuleRepository backed by an AWS DynamoDB table."""

    def __init__(
        self,
        table_name: str,
        session: aioboto3.Session | None = None,
        endpoint_url: str | None = None,
        trigger_event_index: str = "trigger_event-index",
    ) -> None:
        self._table_name = table_name
        self._session = session or aioboto3.Session()
        self._endpoint_url = endpoint_url
        self._trigger_event_index = trigger_event_index

    def _table_resource(self):  # type: ignore[no-untyped-def]
        return self._session.resource("dynamodb", endpoint_url=self._endpoint_url)

    async def list_for_event(self, event: OrderEvent) -> list[BusinessRule]:
        async with self._table_resource() as ddb:
            table = await ddb.Table(self._table_name)
            response = await table.query(
                IndexName=self._trigger_event_index,
                KeyConditionExpression=Key("trigger_event").eq(event.value),
            )
        items = response.get("Items", [])
        return [rule_from_item(item) for item in items]

    async def save(self, rule: BusinessRule) -> None:
        async with self._table_resource() as ddb:
            table = await ddb.Table(self._table_name)
            await table.put_item(Item=rule_to_item(rule))
