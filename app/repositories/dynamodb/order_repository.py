"""DynamoDB implementation of OrderRepository.

Uses conditional writes to enforce optimistic locking — the Order entity
already carries a ``version`` field; we instruct DynamoDB to accept the
write only if the stored version matches the expected one. If the
condition fails, we raise ``ConcurrencyError`` which the service layer
translates into a retry or a 409 HTTP response.
"""

from __future__ import annotations

from uuid import UUID

import aioboto3
from botocore.exceptions import ClientError

from app.domain.entities import Order
from app.domain.exceptions import ConcurrencyError, OrderNotFoundError
from app.repositories.base import OrderRepository
from app.repositories.dynamodb.serialization import order_from_item, order_to_item


class DynamoDBOrderRepository(OrderRepository):
    """OrderRepository backed by an AWS DynamoDB table."""

    def __init__(
        self,
        table_name: str,
        session: aioboto3.Session | None = None,
        endpoint_url: str | None = None,
    ) -> None:
        self._table_name = table_name
        self._session = session or aioboto3.Session()
        self._endpoint_url = endpoint_url

    def _table_resource(self):  # type: ignore[no-untyped-def]
        """Return an async context manager that yields the DynamoDB Table."""
        return self._session.resource("dynamodb", endpoint_url=self._endpoint_url)

    async def get(self, order_id: UUID) -> Order:
        async with self._table_resource() as ddb:
            table = await ddb.Table(self._table_name)
            response = await table.get_item(Key={"id": str(order_id)})
        item = response.get("Item")
        if item is None:
            raise OrderNotFoundError(order_id)
        return order_from_item(item)

    async def save(self, order: Order) -> None:
        item = order_to_item(order)
        try:
            async with self._table_resource() as ddb:
                table = await ddb.Table(self._table_name)
                if order.version == 1 and not order.events:
                    # First save of a brand-new order: must not yet exist.
                    await table.put_item(
                        Item=item,
                        ConditionExpression="attribute_not_exists(id)",
                    )
                elif order.version == 0:
                    # Order created via create_order() — version is 0.
                    await table.put_item(
                        Item=item,
                        ConditionExpression="attribute_not_exists(id)",
                    )
                else:
                    # Update path: the stored version must be exactly one less.
                    expected_version = order.version - 1
                    await table.put_item(
                        Item=item,
                        ConditionExpression="version = :expected",
                        ExpressionAttributeValues={":expected": expected_version},
                    )
        except ClientError as exc:
            if exc.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise ConcurrencyError(
                    order_id=order.id,
                    expected_version=order.version - 1,
                    actual_version=-1,  # we don't know the actual without a re-read
                ) from exc
            raise

    async def list_all(self) -> list[Order]:
        async with self._table_resource() as ddb:
            table = await ddb.Table(self._table_name)
            response = await table.scan()
        items = response.get("Items", [])
        return [order_from_item(item) for item in items]
