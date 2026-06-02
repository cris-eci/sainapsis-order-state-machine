"""Order service - orchestration layer.

Coordinates the domain state machine, the repository, the handler
registry, and the idempotency cache. Concurrency is handled at the
storage level: the repository's optimistic-lock check (via the order's
``version`` field) detects concurrent updates and raises
``ConcurrencyError``; the service retries the operation a bounded
number of times before propagating the error.

Emits structured logs and CloudWatch metrics via Powertools - see
``app.observability`` for the shared clients.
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
from app.handlers import HandlerContext, dispatch
from app.observability import MetricUnit, logger, metrics
from app.repositories.base import OrderRepository
from app.repositories.idempotency_store import IdempotencyStore
from app.repositories.rule_repository import RuleRepository
from app.repositories.support_ticket_repository import SupportTicketRepository


class OrderService:
    """Stateless coordinator around the order repository."""

    def __init__(
        self,
        order_repository: OrderRepository,
        support_ticket_repository: SupportTicketRepository,
        idempotency_store: IdempotencyStore,
        max_concurrency_retries: int = 5,
        retry_base_delay_seconds: float = 0.01,
        rule_repository: RuleRepository | None = None,
    ) -> None:
        self._orders = order_repository
        self._idempotency = idempotency_store
        self._handler_context = HandlerContext(
            support_tickets=support_ticket_repository,
            rules=rule_repository,
        )
        self._max_concurrency_retries = max_concurrency_retries
        self._retry_base_delay = retry_base_delay_seconds

    async def create_order(self, product_ids: list[str], amount: float) -> Order:
        order = Order.create(product_ids=product_ids, amount=amount)
        await self._orders.save(order)
        logger.info(
            "order_created",
            extra={"order_id": str(order.id), "amount": amount},
        )
        metrics.add_metric(name="OrdersCreated", unit=MetricUnit.Count, value=1)
        return order

    async def get_order(self, order_id: UUID) -> Order:
        return await self._orders.get(order_id)

    async def list_orders(self) -> list[Order]:
        return await self._orders.list_all()

    async def process_event(
        self,
        order_id: UUID,
        event: OrderEvent,
        metadata: dict[str, Any] | None = None,
        idempotency_key: str | None = None,
    ) -> Order:
        last_error: ConcurrencyError | None = None
        for attempt in range(self._max_concurrency_retries):
            try:
                result = await self._process_event_attempt(
                    order_id=order_id,
                    event=event,
                    metadata=metadata,
                    idempotency_key=idempotency_key,
                )
            except ConcurrencyError as exc:
                last_error = exc
                metrics.add_metric(name="OptimisticLockRetries", unit=MetricUnit.Count, value=1)
                if attempt < self._max_concurrency_retries - 1:
                    await asyncio.sleep(self._retry_base_delay * (attempt + 1))
                continue

            metrics.add_metric(name="EventsProcessed", unit=MetricUnit.Count, value=1)
            metrics.add_metadata(key="event_type", value=event.value)
            return result

        assert last_error is not None
        logger.error(
            "process_event_exhausted_retries",
            extra={
                "order_id": str(order_id),
                "event": event.value,
                "attempts": self._max_concurrency_retries,
            },
        )
        raise last_error

    async def _process_event_attempt(
        self,
        order_id: UUID,
        event: OrderEvent,
        metadata: dict[str, Any] | None,
        idempotency_key: str | None,
    ) -> Order:
        if idempotency_key is not None:
            cached = await self._idempotency.get(idempotency_key)
            if cached is not None:
                logger.info(
                    "idempotency_cache_hit",
                    extra={"key": idempotency_key, "order_id": str(cached.id)},
                )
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
        try:
            await dispatch(event, order, metadata or {}, self._handler_context)
        except Exception:
            # Side effects must not break the primary state transition once
            # the order was persisted successfully.
            logger.exception(
                "event_side_effect_failed",
                extra={
                    "order_id": str(order_id),
                    "event": event.value,
                },
            )

        if idempotency_key is not None:
            await self._idempotency.put(idempotency_key, order)

        logger.info(
            "event_processed",
            extra={
                "order_id": str(order_id),
                "event": event.value,
                "from_state": previous_state.value,
                "to_state": next_state.value,
                "version": order.version,
            },
        )
        return order
