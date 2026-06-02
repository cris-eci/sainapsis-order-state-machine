"""DynamoDB implementation of IdempotencyStore with automatic TTL.

Items written to this table carry an ``expires_at`` epoch-seconds
attribute. DynamoDB's TTL feature deletes them automatically within
48 hours of expiry - no cron job needed. The default TTL here is 24h,
matching Stripe's convention.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import aioboto3

from app.domain.entities import Order
from app.repositories.dynamodb.serialization import order_from_item, order_to_item
from app.repositories.idempotency_store import IdempotencyStore

DEFAULT_TTL = timedelta(hours=24)


class DynamoDBIdempotencyStore(IdempotencyStore):
    """IdempotencyStore backed by an AWS DynamoDB table with TTL."""

    def __init__(
        self,
        table_name: str,
        session: aioboto3.Session | None = None,
        endpoint_url: str | None = None,
        ttl: timedelta = DEFAULT_TTL,
    ) -> None:
        self._table_name = table_name
        self._session = session or aioboto3.Session()
        self._endpoint_url = endpoint_url
        self._ttl = ttl

    def _table_resource(self):  # type: ignore[no-untyped-def]
        return self._session.resource("dynamodb", endpoint_url=self._endpoint_url)

    async def get(self, key: str) -> Order | None:
        async with self._table_resource() as ddb:
            table = await ddb.Table(self._table_name)
            response = await table.get_item(Key={"key": key})
        item = response.get("Item")
        if item is None:
            return None
        return order_from_item(item["order"])

    async def put(self, key: str, order: Order) -> None:
        expires_at = int((datetime.now(UTC) + self._ttl).timestamp())
        async with self._table_resource() as ddb:
            table = await ddb.Table(self._table_name)
            await table.put_item(
                Item={
                    "key": key,
                    "order": order_to_item(order),
                    "expires_at": expires_at,
                }
            )
