"""Order service — orchestration layer.

Coordinates the domain state machine, the repository, and per-order
concurrency. The service is the only place that mutates orders; domain
entities and the repository are passive collaborators.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.domain.entities import Order, OrderEventLog
from app.domain.enums import OrderEvent
from app.domain.state_machine import transition
from app.handlers.registry import HandlerContext, dispatch
from app.repositories.base import OrderRepository
from app.repositories.idempotency_store import IdempotencyStore
from app.repositories.support_ticket_repository import SupportTicketRepository


class OrderService:
    """Stateless coordinator around an ``OrderRepository``.

    The service holds per-order ``asyncio.Lock`` instances so that two
    events targeting the same order are serialized, while events for
    different orders run concurrently.
    """

    def __init__(
        self,
        order_repository: OrderRepository,
        support_ticket_repository: SupportTicketRepository,
        idempotency_store: IdempotencyStore,
    ) -> None:
        self._orders = order_repository
        self._idempotency = idempotency_store
        self._handler_context = HandlerContext(support_tickets=support_ticket_repository)
        self._locks: dict[UUID, asyncio.Lock] = {}
        self._locks_guard = asyncio.Lock()

    async def create_order(self, product_ids: list[str], amount: float) -> Order:
        """Create a new order in the initial ``Pending`` state and persist it."""
        order = Order.create(product_ids=product_ids, amount=amount)
        await self._orders.save(order)
        return order

    async def process_event(
        self,
        order_id: UUID,
        event: OrderEvent,
        metadata: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> Order:
        """Apply ``event`` to the order with ``order_id``.

        Loads the order, computes the next state via the domain state
        machine, appends an audit-log entry, bumps the optimistic-lock
        version, and persists. The whole sequence runs under a per-order
        lock so concurrent events on the same order are serialized.

        When ``idempotency_key`` is provided, the result of the first
        successful call is cached under the key; subsequent calls with
        the same key return the cached order without re-applying the
        transition or re-dispatching handlers. Errors are NOT cached.

        Raises:
            OrderNotFoundError: if the id does not exist.
            InvalidTransitionError: if the (state, event) pair has no
                valid transition.
            ConcurrencyError: if the repository rejects the save (should
                not happen under the per-order lock; defensive).
        """
        lock = await self._lock_for(order_id)
        async with lock:
            if idempotency_key is not None:
                cached = await self._idempotency.get(idempotency_key)
                if cached is not None:
                    return cached

            order = await self._orders.get(order_id)
            previous_state = order.state
            next_state = transition(previous_state, event)

            now = datetime.now(UTC)
            order.state = next_state
            order.updated_at = now
            order.version += 1
            order.events.append(
                OrderEventLog(
                    event=event,
                    from_state=previous_state,
                    to_state=next_state,
                    occurred_at=now,
                    metadata=metadata or {},
                )
            )
            await self._orders.save(order)
            await dispatch(event, order, metadata or {}, self._handler_context)

            if idempotency_key is not None:
                await self._idempotency.put(idempotency_key, order)

            return order

    async def _lock_for(self, order_id: UUID) -> asyncio.Lock:
        """Return the lock for ``order_id``, creating it on first use.

        Access to ``self._locks`` itself is guarded by ``_locks_guard``
        to make the lazy-init safe under concurrency.
        """
        async with self._locks_guard:
            lock = self._locks.get(order_id)
            if lock is None:
                lock = asyncio.Lock()
                self._locks[order_id] = lock
            return lock

    async def get_order(self, order_id: UUID) -> Order:
        """Return the order with ``order_id`` or raise OrderNotFoundError."""
        return await self._orders.get(order_id)

    async def list_orders(self) -> list[Order]:
        """Return all orders in the system (no ordering guarantee)."""
        return await self._orders.list_all()
