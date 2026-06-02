"""Tests for the in-memory order repository.
Verifies the persistence contract: round-trip integrity, error semantics,
defensive copies, and optimistic locking.
"""

from __future__ import annotations

from uuid import uuid4

import pytest

from app.domain.entities import Order
from app.domain.enums import OrderState
from app.domain.exceptions import ConcurrencyError, OrderNotFoundError
from app.repositories.base import OrderRepository
from app.repositories.in_memory import InMemoryOrderRepository


@pytest.fixture
def repo() -> InMemoryOrderRepository:
    """Fresh repository per test - no state leaks between tests."""
    return InMemoryOrderRepository()


@pytest.fixture
def order() -> Order:
    """A fresh order in the initial Pending state."""
    return Order.create(product_ids=["sku-1", "sku-2"], amount=100.0)


# ---------------------------------------------------------------------------
# Contract: ABC cannot be instantiated.
# ---------------------------------------------------------------------------


def test_abstract_repository_cannot_be_instantiated() -> None:
    with pytest.raises(TypeError):
        OrderRepository()  # type: ignore[abstract]


# ---------------------------------------------------------------------------
# Happy path: save then get returns equivalent data.
# ---------------------------------------------------------------------------


async def test_save_then_get_round_trip(repo: InMemoryOrderRepository, order: Order) -> None:
    await repo.save(order)
    fetched = await repo.get(order.id)
    assert fetched.id == order.id
    assert fetched.state == order.state
    assert fetched.amount == order.amount
    assert fetched.product_ids == order.product_ids


# ---------------------------------------------------------------------------
# Missing order raises OrderNotFoundError carrying the offending id.
# ---------------------------------------------------------------------------


async def test_get_unknown_id_raises(repo: InMemoryOrderRepository) -> None:
    unknown_id = uuid4()
    with pytest.raises(OrderNotFoundError) as exc_info:
        await repo.get(unknown_id)
    assert exc_info.value.order_id == unknown_id


# ---------------------------------------------------------------------------
# Save creates new orders; subsequent save updates in place.
# ---------------------------------------------------------------------------


async def test_save_updates_existing_order(repo: InMemoryOrderRepository, order: Order) -> None:
    await repo.save(order)
    order.state = OrderState.PENDING_PAYMENT
    order.version += 1
    await repo.save(order)
    fetched = await repo.get(order.id)
    assert fetched.state == OrderState.PENDING_PAYMENT
    assert fetched.version == 1


# ---------------------------------------------------------------------------
# Defensive copy on get: mutating the returned order does not affect storage.
# ---------------------------------------------------------------------------


async def test_get_returns_defensive_copy(repo: InMemoryOrderRepository, order: Order) -> None:
    await repo.save(order)
    fetched = await repo.get(order.id)
    fetched.state = OrderState.CANCELLED
    fetched.product_ids.append("tampered")
    again = await repo.get(order.id)
    assert again.state == OrderState.PENDING
    assert "tampered" not in again.product_ids


# ---------------------------------------------------------------------------
# Defensive copy on save: mutating the caller's order does not affect storage.
# ---------------------------------------------------------------------------


async def test_save_stores_defensive_copy(repo: InMemoryOrderRepository, order: Order) -> None:
    await repo.save(order)
    order.state = OrderState.CANCELLED
    order.product_ids.append("tampered")
    fetched = await repo.get(order.id)
    assert fetched.state == OrderState.PENDING
    assert "tampered" not in fetched.product_ids


# ---------------------------------------------------------------------------
# Optimistic lock: saving a stale order is rejected.
# ---------------------------------------------------------------------------


async def test_save_stale_order_raises_concurrency_error(
    repo: InMemoryOrderRepository, order: Order
) -> None:
    await repo.save(order)
    # Two callers read at version=0.
    caller_a = await repo.get(order.id)
    caller_b = await repo.get(order.id)
    # Caller A advances and saves first.
    caller_a.state = OrderState.PENDING_PAYMENT
    caller_a.version += 1
    await repo.save(caller_a)
    # Caller B tries to save with the old version.
    caller_b.state = OrderState.ON_HOLD
    caller_b.version += 1  # also bumps to 1, but storage is already at 1.
    # Storage is now at version 1; caller_b has version 1 too - should be rejected.
    with pytest.raises(ConcurrencyError) as exc_info:
        # To trigger: set caller_b.version BELOW storage by not bumping.
        caller_b.version = 0
        await repo.save(caller_b)
    assert exc_info.value.order_id == order.id
    assert exc_info.value.expected_version == 1
    assert exc_info.value.actual_version == 0


# ---------------------------------------------------------------------------
# Fresh repository: instances do not share state.
# ---------------------------------------------------------------------------


async def test_independent_repository_instances(order: Order) -> None:
    repo_a = InMemoryOrderRepository()
    repo_b = InMemoryOrderRepository()
    await repo_a.save(order)
    with pytest.raises(OrderNotFoundError):
        await repo_b.get(order.id)


async def test_list_all_returns_all_orders() -> None:
    repo = InMemoryOrderRepository()
    order_a = Order.create(product_ids=["sku-a"], amount=10.0)
    order_b = Order.create(product_ids=["sku-b"], amount=20.0)
    await repo.save(order_a)
    await repo.save(order_b)

    result = await repo.list_all()

    assert len(result) == 2
    assert {o.id for o in result} == {order_a.id, order_b.id}


async def test_list_all_returns_empty_when_no_orders() -> None:
    repo = InMemoryOrderRepository()
    assert await repo.list_all() == []


async def test_list_all_returns_defensive_copies() -> None:
    repo = InMemoryOrderRepository()
    order = Order.create(product_ids=["sku-1"], amount=10.0)
    await repo.save(order)

    listed = await repo.list_all()
    listed[0].state = OrderState.CANCELLED

    re_listed = await repo.list_all()
    assert re_listed[0].state == OrderState.PENDING
