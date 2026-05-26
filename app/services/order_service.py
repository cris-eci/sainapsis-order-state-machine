"""Order service — orchestration layer.

Coordinates the domain state machine, the repository, the handler
registry, and the idempotency cache. Concurrency is handled at the
storage level: the repository's optimistic-lock check (via the order's
``version`` field) detects concurrent updates and raises
``ConcurrencyError``; the service retries the operation a bounded
number of times before propagating the error.

This contract is the same for both the in-memory and DynamoDB backends.
The previous in-process ``asyncio.Lock`` was removed because it would
not protect across Lambda container boundaries — DynamoDB conditional
writes are the source of truth for distributed serialization.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from app.domain.entities import Order, OrderEventLog
from app.domain.enums import OrderEvent
from app.domain.exceptions import ConcurrencyError
from app.domain.state_machine import transition
from app.handlers.registry import HandlerContext, dispatch
from app.repositories.base import OrderRepository
from app.repositories.idempotency_store import IdempotencyStore
from app.repositories.support_ticket_repository import SupportTicketRepository


class OrderService:
    """Stateless coordinator around the order repository.

    Concurrency safety is delegated to the storage layer: each save is
    a conditional write keyed on ``order.version``. If two callers race,
    one succeeds and the other receives ``ConcurrencyError``. The service
    retries failed attempts with a small exponential backoff before
    giving up.
    """

    def __init__(
        self,
        order_repository: OrderRepository,
        support_ticket_repository: SupportTicketRepository,
        idempotency_store: IdempotencyStore,
        max_concurrency_retries: int = 5,
        retry_base_delay_seconds: float = 0.01,
    ) -> None:
        self._orders = order_repository
        self._idempotency = idempotency_store
        self._handler_context = HandlerContext(support_tickets=support_ticket_repository)
        self._max_concurrency_retries = max_concurrency_retries
        self._retry_base_delay = retry_base_delay_seconds

    async def create_order(self, product_ids: list[str], amount: float) -> Order:
        """Create a new order in the initial ``Pending`` state and persist it."""
        order = Order.create(product_ids=product_ids, amount=amount)
        await self._orders.save(order)
        return order

    async def get_order(self, order_id: UUID) -> Order:
        """Return the order with ``order_id`` or raise ``OrderNotFoundError``."""
        return await self._orders.get(order_id)

    async def list_orders(self) -> list[Order]:
        """Return all orders in the system (no ordering guarantee)."""
        return await self._orders.list_all()

    async def process_event(
        self,
        order_id: UUID,
        event: OrderEvent,
        metadata: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> Order:
        """Apply ``event`` to the order with ``order_id``.

        Retries up to ``max_concurrency_retries`` times if the repository
        rejects the save with ``ConcurrencyError`` — each retry re-reads
        the order so the new version is taken into account.

        Raises:
            OrderNotFoundError: if the id does not exist.
            InvalidTransitionError: if the (state, event) pair is invalid.
            ConcurrencyError: if all retries fail.
        """
        last_error: ConcurrencyError | None = None
        for attempt in range(self._max_concurrency_retries):
            try:
                return await self._process_event_attempt(
                    order_id=order_id,
                    event=event,
                    metadata=metadata,
                    idempotency_key=idempotency_key,
                )
            except ConcurrencyError as exc:
                last_error = exc
                if attempt < self._max_concurrency_retries - 1:
                    await asyncio.sleep(self._retry_base_delay * (attempt + 1))
        assert last_error is not None
        raise last_error

    async def _process_event_attempt(
        self,
        order_id: UUID,
        event: OrderEvent,
        metadata: dict[str, Any] | None,
        idempotency_key: str | None,
    ) -> Order:
        """Single attempt of ``process_event``. May raise ``ConcurrencyError``."""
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
