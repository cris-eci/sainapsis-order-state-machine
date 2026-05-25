"""Tests for the IdempotencyStore."""

from __future__ import annotations

import pytest

from app.domain.entities import Order
from app.domain.enums import OrderState
from app.repositories.idempotency_store import (
    IdempotencyStore,
    InMemoryIdempotencyStore,
)


@pytest.fixture
def store() -> InMemoryIdempotencyStore:
    return InMemoryIdempotencyStore()


@pytest.fixture
def order() -> Order:
    return Order.create(product_ids=["sku-1"], amount=10.0)


def test_abstract_store_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        IdempotencyStore()  # type: ignore[abstract]


async def test_get_returns_none_for_unknown_key(
    store: InMemoryIdempotencyStore,
) -> None:
    assert await store.get("unseen") is None


async def test_round_trip(store: InMemoryIdempotencyStore, order: Order) -> None:
    await store.put("key-1", order)

    fetched = await store.get("key-1")

    assert fetched is not None
    assert fetched.id == order.id


async def test_get_returns_defensive_copy(store: InMemoryIdempotencyStore, order: Order) -> None:
    await store.put("key-1", order)

    fetched = await store.get("key-1")
    assert fetched is not None
    fetched.state = OrderState.CANCELLED

    re_fetched = await store.get("key-1")
    assert re_fetched is not None
    assert re_fetched.state == OrderState.PENDING


async def test_put_takes_defensive_copy(store: InMemoryIdempotencyStore, order: Order) -> None:
    await store.put("key-1", order)
    order.state = OrderState.CANCELLED

    fetched = await store.get("key-1")
    assert fetched is not None
    assert fetched.state == OrderState.PENDING
