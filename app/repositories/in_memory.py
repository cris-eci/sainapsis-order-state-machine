"""In-memory implementations of the repository interfaces.
Backed by a process-local dict. Suitable for development, tests, and the
MVP described in the spec. Not safe across processes — production would
swap this for a database-backed impl behind the same interface.
"""

from __future__ import annotations

import copy
from uuid import UUID

from app.domain.entities import Order
from app.domain.exceptions import ConcurrencyError, OrderNotFoundError
from app.repositories.base import OrderRepository


class InMemoryOrderRepository(OrderRepository):
    """Process-local order store backed by a dict.
    Stores defensive copies on ``save`` and returns defensive copies on
    ``get`` so callers cannot mutate the stored entity by accident.
    """

    def __init__(self) -> None:
        self._orders: dict[UUID, Order] = {}

    async def get(self, order_id: UUID) -> Order:
        stored = self._orders.get(order_id)
        if stored is None:
            raise OrderNotFoundError(order_id)
        return copy.deepcopy(stored)

    async def save(self, order: Order) -> None:
        existing = self._orders.get(order.id)
        if existing is not None and existing.version > order.version:
            raise ConcurrencyError(
                order_id=order.id,
                expected_version=existing.version,
                actual_version=order.version,
            )
        self._orders[order.id] = copy.deepcopy(order)

    async def list_all(self) -> list[Order]:
        return [copy.deepcopy(order) for order in self._orders.values()]
