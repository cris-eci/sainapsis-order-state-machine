"""Repository port for orders."""

from __future__ import annotations

from abc import ABC, abstractmethod
from uuid import UUID

from app.domain.entities import Order


class OrderRepository(ABC):
    """Persistence contract for orders.
    Methods are ``async`` so the service layer stays uniform whether the
    backend is an in-memory dict or a remote database. ``async`` is a
    superset of ``sync`` from the caller's perspective: in-memory impls
    simply don't ``await`` anything internally.
    """

    @abstractmethod
    async def get(self, order_id: UUID) -> Order:
        """Return the order with the given id.
        Raises:
            OrderNotFoundError: if no order with this id exists.
        """

    @abstractmethod
    async def save(self, order: Order) -> None:
        """Persist the order, creating or updating in place.
        Optimistic-lock contract: if a stored order with the same id has
        a higher ``version`` than the one being saved, the write is
        rejected with ``ConcurrencyError``. Callers are responsible for
        bumping ``order.version`` on each successful state transition.
        """

    @abstractmethod
    async def list_all(self) -> list[Order]: ...
