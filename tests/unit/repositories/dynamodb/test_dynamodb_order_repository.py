"""Tests for DynamoDBOrderRepository using moto.server for AWS mocking."""

from __future__ import annotations

from uuid import uuid4

import aioboto3
import pytest

from app.domain.entities import Order
from app.domain.exceptions import ConcurrencyError, OrderNotFoundError
from app.repositories.dynamodb.order_repository import DynamoDBOrderRepository
from tests.unit.repositories.dynamodb.conftest import ORDERS_TABLE


def _repo(session: aioboto3.Session, endpoint: str) -> DynamoDBOrderRepository:
    return DynamoDBOrderRepository(table_name=ORDERS_TABLE, session=session, endpoint_url=endpoint)


async def test_save_then_get_round_trips(aws_endpoint: str, session: aioboto3.Session) -> None:
    repo = _repo(session, aws_endpoint)
    order = Order.create(product_ids=["sku-1"], amount=42.0)

    await repo.save(order)
    fetched = await repo.get(order.id)

    assert fetched.id == order.id
    assert fetched.amount == 42.0
    assert fetched.state == order.state


async def test_get_missing_raises_not_found(aws_endpoint: str, session: aioboto3.Session) -> None:
    repo = _repo(session, aws_endpoint)

    with pytest.raises(OrderNotFoundError):
        await repo.get(uuid4())


async def test_save_new_order_twice_raises_concurrency(
    aws_endpoint: str, session: aioboto3.Session
) -> None:
    repo = _repo(session, aws_endpoint)
    order = Order.create(product_ids=["sku-1"], amount=10.0)

    await repo.save(order)

    with pytest.raises(ConcurrencyError):
        await repo.save(order)


async def test_update_with_stale_version_raises_concurrency(
    aws_endpoint: str, session: aioboto3.Session
) -> None:
    repo = _repo(session, aws_endpoint)
    order = Order.create(product_ids=["sku-1"], amount=10.0)
    await repo.save(order)

    stale = await repo.get(order.id)
    stale.version = 99

    with pytest.raises(ConcurrencyError):
        await repo.save(stale)


async def test_list_all_returns_saved_orders(aws_endpoint: str, session: aioboto3.Session) -> None:
    repo = _repo(session, aws_endpoint)
    a = Order.create(product_ids=["sku-a"], amount=10.0)
    b = Order.create(product_ids=["sku-b"], amount=20.0)
    await repo.save(a)
    await repo.save(b)

    result = await repo.list_all()

    ids = {o.id for o in result}
    assert ids == {a.id, b.id}
