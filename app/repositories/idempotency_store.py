"""IdempotencyStore - keyed cache of completed process_event results.

A store entry maps an idempotency key to a snapshot of the order at
the moment the original request completed. Subsequent calls with the
same key return the snapshot without re-executing the operation.
"""

from __future__ import annotations

import copy
from abc import ABC, abstractmethod

from app.domain.entities import Order


class IdempotencyStore(ABC):
    """Persistence port for idempotency results."""

    @abstractmethod
    async def get(self, key: str) -> Order | None:
        """Return the cached order for ``key`` or ``None`` if unseen."""

    @abstractmethod
    async def put(self, key: str, order: Order) -> None:
        """Record ``order`` as the result for ``key``."""


class InMemoryIdempotencyStore(IdempotencyStore):
    """In-memory implementation with defensive copies on read and write."""

    def __init__(self) -> None:
        self._entries: dict[str, Order] = {}

    async def get(self, key: str) -> Order | None:
        stored = self._entries.get(key)
        if stored is None:
            return None
        return copy.deepcopy(stored)

    async def put(self, key: str, order: Order) -> None:
        self._entries[key] = copy.deepcopy(order)
