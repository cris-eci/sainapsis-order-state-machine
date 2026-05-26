"""DynamoDB implementation of SupportTicketRepository."""

from __future__ import annotations

from uuid import UUID

import aioboto3
from boto3.dynamodb.conditions import Key

from app.repositories.dynamodb.serialization import ticket_from_item, ticket_to_item
from app.repositories.support_ticket_repository import (
    SupportTicket,
    SupportTicketRepository,
)


class DynamoDBSupportTicketRepository(SupportTicketRepository):
    """SupportTicketRepository backed by an AWS DynamoDB table.

    The table is keyed by ticket ``id`` and has a global secondary index
    on ``order_id`` to make ``list_for_order`` an efficient query.
    """

    def __init__(
        self,
        table_name: str,
        session: aioboto3.Session | None = None,
        endpoint_url: str | None = None,
        order_id_index: str = "order_id-index",
    ) -> None:
        self._table_name = table_name
        self._session = session or aioboto3.Session()
        self._endpoint_url = endpoint_url
        self._order_id_index = order_id_index

    def _table_resource(self):  # type: ignore[no-untyped-def]
        return self._session.resource("dynamodb", endpoint_url=self._endpoint_url)

    async def save(self, ticket: SupportTicket) -> None:
        async with self._table_resource() as ddb:
            table = await ddb.Table(self._table_name)
            await table.put_item(Item=ticket_to_item(ticket))

    async def list_for_order(self, order_id: UUID) -> list[SupportTicket]:
        async with self._table_resource() as ddb:
            table = await ddb.Table(self._table_name)
            response = await table.query(
                IndexName=self._order_id_index,
                KeyConditionExpression=Key("order_id").eq(str(order_id)),
            )
        items = response.get("Items", [])
        return [ticket_from_item(item) for item in items]
