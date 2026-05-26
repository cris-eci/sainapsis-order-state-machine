"""Tests for DynamoDBIdempotencyStore."""

from __future__ import annotations

import aioboto3

from app.domain.entities import Order
from app.repositories.dynamodb.idempotency_store import DynamoDBIdempotencyStore
from tests.unit.repositories.dynamodb.conftest import IDEMPOTENCY_TABLE


def _store(session: aioboto3.Session, endpoint: str) -> DynamoDBIdempotencyStore:
    return DynamoDBIdempotencyStore(
        table_name=IDEMPOTENCY_TABLE, session=session, endpoint_url=endpoint
    )


async def test_round_trip(aws_endpoint: str, session: aioboto3.Session) -> None:
    store = _store(session, aws_endpoint)
    order = Order.create(product_ids=["sku-1"], amount=42.0)

    await store.put("k1", order)
    fetched = await store.get("k1")

    assert fetched is not None
    assert fetched.id == order.id


async def test_get_unknown_returns_none(aws_endpoint: str, session: aioboto3.Session) -> None:
    store = _store(session, aws_endpoint)

    assert await store.get("nope") is None
