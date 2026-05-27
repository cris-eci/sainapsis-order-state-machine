"""Tests for DynamoDBSupportTicketRepository."""

from __future__ import annotations

from uuid import uuid4

import aioboto3

from app.repositories.dynamodb.support_ticket_repository import (
    DynamoDBSupportTicketRepository,
)
from app.repositories.support_ticket_repository import SupportTicket
from tests.unit.repositories.dynamodb.conftest import ORDER_ID_INDEX, TICKETS_TABLE


def _repo(session: aioboto3.Session, endpoint: str) -> DynamoDBSupportTicketRepository:
    return DynamoDBSupportTicketRepository(
        table_name=TICKETS_TABLE,
        session=session,
        endpoint_url=endpoint,
        order_id_index=ORDER_ID_INDEX,
    )


async def test_save_and_list_by_order(aws_endpoint: str, session: aioboto3.Session) -> None:
    repo = _repo(session, aws_endpoint)
    order_id = uuid4()
    ticket = SupportTicket(
        order_id=order_id,
        reason="high_value",
        metadata={"amount": 1500.0, "gateway": {"latency_ms": 22.5}},
    )

    await repo.save(ticket)
    listed = await repo.list_for_order(order_id)

    assert len(listed) == 1
    assert listed[0].reason == "high_value"
    assert listed[0].metadata == {"amount": 1500.0, "gateway": {"latency_ms": 22.5}}


async def test_list_for_order_isolates(aws_endpoint: str, session: aioboto3.Session) -> None:
    repo = _repo(session, aws_endpoint)
    order_a = uuid4()
    order_b = uuid4()
    await repo.save(SupportTicket(order_id=order_a, reason="a"))
    await repo.save(SupportTicket(order_id=order_b, reason="b"))

    listed = await repo.list_for_order(order_a)

    assert len(listed) == 1
    assert listed[0].reason == "a"


async def test_list_for_order_empty_when_unknown(
    aws_endpoint: str, session: aioboto3.Session
) -> None:
    repo = _repo(session, aws_endpoint)

    assert await repo.list_for_order(uuid4()) == []
