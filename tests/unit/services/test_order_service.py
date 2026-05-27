"""Tests for the OrderService orchestration layer.

Covers happy paths, error propagation, audit logging, and the per-order
concurrency contract.
"""

from __future__ import annotations

import asyncio

import pytest

from app.domain.enums import OrderEvent, OrderState
from app.domain.exceptions import ConcurrencyError, InvalidTransitionError, OrderNotFoundError
from app.handlers import payment_failed_handler  # noqa: F401  -- auto-register
from app.repositories.idempotency_store import InMemoryIdempotencyStore
from app.repositories.in_memory import InMemoryOrderRepository
from app.repositories.support_ticket_repository import (
    InMemorySupportTicketRepository,
    SupportTicket,
    SupportTicketRepository,
)
from app.services.order_service import OrderService


@pytest.fixture
def service() -> OrderService:
    """A fresh service backed by a fresh in-memory repository."""
    return OrderService(
        order_repository=InMemoryOrderRepository(),
        support_ticket_repository=InMemorySupportTicketRepository(),
        idempotency_store=InMemoryIdempotencyStore(),
    )


# ---------------------------------------------------------------------------
# create_order
# ---------------------------------------------------------------------------


async def test_create_order_returns_pending(service: OrderService) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=42.0)
    assert order.state == OrderState.PENDING
    assert order.product_ids == ["sku-1"]
    assert order.amount == 42.0
    assert order.version == 0
    assert order.events == []


async def test_create_order_persists(service: OrderService) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=42.0)
    fetched = await service._orders.get(order.id)
    assert fetched.id == order.id
    assert fetched.state == OrderState.PENDING


# ---------------------------------------------------------------------------
# process_event happy paths
# ---------------------------------------------------------------------------


async def test_process_event_applies_transition(service: OrderService) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)
    updated = await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED)
    assert updated.state == OrderState.PENDING_PAYMENT
    assert updated.version == 1


async def test_process_event_appends_to_event_log(service: OrderService) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)
    updated = await service.process_event(
        order.id,
        OrderEvent.NO_VERIFICATION_NEEDED,
        metadata={"reason": "trusted-customer"},
    )

    assert len(updated.events) == 1
    log_entry = updated.events[0]
    assert log_entry.event == OrderEvent.NO_VERIFICATION_NEEDED
    assert log_entry.from_state == OrderState.PENDING
    assert log_entry.to_state == OrderState.PENDING_PAYMENT
    assert log_entry.metadata == {"reason": "trusted-customer"}


async def test_process_event_defaults_metadata_to_empty_dict(service: OrderService) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)
    updated = await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED)
    assert updated.events[0].metadata == {}


async def test_process_event_full_lifecycle(service: OrderService) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)
    await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED)
    await service.process_event(order.id, OrderEvent.PAYMENT_SUCCESSFUL)
    await service.process_event(order.id, OrderEvent.PREPARING_SHIPMENT)
    await service.process_event(order.id, OrderEvent.ITEM_DISPATCHED)
    final = await service.process_event(order.id, OrderEvent.ITEM_RECEIVED_BY_CUSTOMER)
    assert final.state == OrderState.DELIVERED

    assert final.version == 5
    assert len(final.events) == 5


# ---------------------------------------------------------------------------
# process_event error propagation
# ---------------------------------------------------------------------------


async def test_process_event_unknown_order_raises(service: OrderService) -> None:
    from uuid import uuid4

    unknown_id = uuid4()
    with pytest.raises(OrderNotFoundError) as exc_info:
        await service.process_event(unknown_id, OrderEvent.NO_VERIFICATION_NEEDED)
    assert exc_info.value.order_id == unknown_id


async def test_process_event_invalid_transition_raises(service: OrderService) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)
    with pytest.raises(InvalidTransitionError) as exc_info:
        await service.process_event(order.id, OrderEvent.ITEM_DISPATCHED)

    assert exc_info.value.state == OrderState.PENDING
    assert exc_info.value.event == OrderEvent.ITEM_DISPATCHED


async def test_failed_transition_does_not_persist_changes(service: OrderService) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)
    with pytest.raises(InvalidTransitionError):
        await service.process_event(order.id, OrderEvent.ITEM_DISPATCHED)

    fetched = await service._orders.get(order.id)
    assert fetched.state == OrderState.PENDING
    assert fetched.version == 0
    assert fetched.events == []


# ---------------------------------------------------------------------------
# Concurrency contract
# ---------------------------------------------------------------------------


async def test_concurrent_events_on_same_order_serialize(service: OrderService) -> None:
    """Two events on the same order must apply sequentially, not overwrite.

    Without per-order locking, both coroutines would read the same initial
    state, compute the same next state, and one would clobber the other —
    only one event would appear in the log.
    """
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)

    # PENDING -> PENDING_PAYMENT then PENDING_PAYMENT -> CONFIRMED in parallel.
    await asyncio.gather(
        service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED),
        service.process_event(order.id, OrderEvent.PAYMENT_SUCCESSFUL),
    )

    final = await service._orders.get(order.id)
    assert final.state == OrderState.CONFIRMED
    assert final.version == 2
    assert len(final.events) == 2


async def test_concurrent_events_on_different_orders_run(service: OrderService) -> None:
    order_a = await service.create_order(product_ids=["sku-a"], amount=1.0)
    order_b = await service.create_order(product_ids=["sku-b"], amount=2.0)

    await asyncio.gather(
        service.process_event(order_a.id, OrderEvent.NO_VERIFICATION_NEEDED),
        service.process_event(order_b.id, OrderEvent.PENDING_BIOMETRICAL_VERIFICATION),
    )

    final_a = await service._orders.get(order_a.id)
    final_b = await service._orders.get(order_b.id)

    assert final_a.state == OrderState.PENDING_PAYMENT
    assert final_b.state == OrderState.ON_HOLD


async def test_service_dispatches_handler_after_save() -> None:
    orders = InMemoryOrderRepository()
    tickets = InMemorySupportTicketRepository()
    service = OrderService(
        order_repository=orders,
        support_ticket_repository=tickets,
        idempotency_store=InMemoryIdempotencyStore(),
    )

    order = await service.create_order(product_ids=["sku-1"], amount=2500.0)
    await service.process_event(order.id, OrderEvent.PAYMENT_FAILED)

    saved = await tickets.list_for_order(order.id)
    assert len(saved) == 1
    assert saved[0].metadata == {"amount": 2500.0}


class _FailingSupportTicketRepository(SupportTicketRepository):
    async def save(self, ticket: SupportTicket) -> None:
        raise RuntimeError("ticket backend unavailable")

    async def list_for_order(self, order_id):  # type: ignore[no-untyped-def]
        return []


async def test_handler_failure_does_not_break_state_transition() -> None:
    orders = InMemoryOrderRepository()
    service = OrderService(
        order_repository=orders,
        support_ticket_repository=_FailingSupportTicketRepository(),
        idempotency_store=InMemoryIdempotencyStore(),
    )

    order = await service.create_order(product_ids=["sku-1"], amount=2500.0)
    updated = await service.process_event(order.id, OrderEvent.PAYMENT_FAILED)

    assert updated.state == OrderState.CANCELLED
    assert updated.version == 1
    assert len(updated.events) == 1


# ---------------------------------------------------------------------------
# Idempotency
# ---------------------------------------------------------------------------


async def test_same_idempotency_key_returns_cached_result(
    service: OrderService,
) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)

    first = await service.process_event(
        order.id, OrderEvent.NO_VERIFICATION_NEEDED, idempotency_key="k1"
    )
    second = await service.process_event(
        order.id, OrderEvent.NO_VERIFICATION_NEEDED, idempotency_key="k1"
    )

    assert first.id == second.id
    assert second.state == OrderState.PENDING_PAYMENT


async def test_idempotency_does_not_reapply_transition(
    service: OrderService,
) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)

    await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED, idempotency_key="k1")
    await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED, idempotency_key="k1")

    persisted = await service._orders.get(order.id)
    assert persisted.version == 1
    assert len(persisted.events) == 1


async def test_different_idempotency_keys_both_apply(
    service: OrderService,
) -> None:
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)

    await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED, idempotency_key="k1")
    final = await service.process_event(
        order.id, OrderEvent.PAYMENT_SUCCESSFUL, idempotency_key="k2"
    )

    assert final.state == OrderState.CONFIRMED
    assert final.version == 2


async def test_no_idempotency_key_means_always_process(
    service: OrderService,
) -> None:
    """Without a key, repeated calls fall through to the state machine,
    which rejects the second one because the state has already moved on."""
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)

    await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED)

    with pytest.raises(InvalidTransitionError):
        await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED)


async def test_idempotency_does_not_re_dispatch_handlers() -> None:
    """The handler must fire exactly once even when the second call hits the cache."""
    orders = InMemoryOrderRepository()
    tickets = InMemorySupportTicketRepository()
    service = OrderService(
        order_repository=orders,
        support_ticket_repository=tickets,
        idempotency_store=InMemoryIdempotencyStore(),
    )

    order = await service.create_order(product_ids=["sku-1"], amount=2500.0)
    await service.process_event(order.id, OrderEvent.PAYMENT_FAILED, idempotency_key="k1")
    await service.process_event(order.id, OrderEvent.PAYMENT_FAILED, idempotency_key="k1")

    saved_tickets = await tickets.list_for_order(order.id)
    assert len(saved_tickets) == 1


async def test_failed_transition_is_not_cached(service: OrderService) -> None:
    """If the first call fails, the second call with the same key should retry."""
    order = await service.create_order(product_ids=["sku-1"], amount=10.0)

    with pytest.raises(InvalidTransitionError):
        await service.process_event(order.id, OrderEvent.ITEM_DISPATCHED, idempotency_key="k1")

    result = await service.process_event(
        order.id, OrderEvent.NO_VERIFICATION_NEEDED, idempotency_key="k1"
    )
    assert result.state == OrderState.PENDING_PAYMENT


# ---------------------------------------------------------------------------
# Read operations
# ---------------------------------------------------------------------------


async def test_get_order_returns_existing_order(service: OrderService) -> None:
    created = await service.create_order(product_ids=["sku-1"], amount=10.0)

    fetched = await service.get_order(created.id)

    assert fetched.id == created.id
    assert fetched.state == OrderState.PENDING


async def test_get_order_unknown_raises(service: OrderService) -> None:
    from uuid import uuid4

    with pytest.raises(OrderNotFoundError):
        await service.get_order(uuid4())


async def test_list_orders_returns_all(service: OrderService) -> None:
    a = await service.create_order(product_ids=["sku-a"], amount=10.0)
    b = await service.create_order(product_ids=["sku-b"], amount=20.0)

    result = await service.list_orders()

    assert {o.id for o in result} == {a.id, b.id}


async def test_list_orders_empty(service: OrderService) -> None:
    assert await service.list_orders() == []


# ---------------------------------------------------------------------------
# Concurrency retry
# ---------------------------------------------------------------------------


class _FlakyOrderRepo(InMemoryOrderRepository):
    """Wraps the in-memory repo to raise ConcurrencyError on the first N saves."""

    def __init__(self, fail_first_n: int = 0) -> None:
        super().__init__()
        self.fail_first_n = fail_first_n

    async def save(self, order):  # type: ignore[no-untyped-def]
        if self.fail_first_n > 0:
            self.fail_first_n -= 1
            raise ConcurrencyError(
                order_id=order.id,
                expected_version=order.version - 1,
                actual_version=order.version,
            )
        await super().save(order)


async def test_process_event_retries_on_concurrency_error() -> None:
    """If the repo raises ConcurrencyError twice, the third attempt should succeed."""
    repo = _FlakyOrderRepo(fail_first_n=0)  # start non-flaky for create_order
    service = OrderService(
        order_repository=repo,
        support_ticket_repository=InMemorySupportTicketRepository(),
        idempotency_store=InMemoryIdempotencyStore(),
        retry_base_delay_seconds=0.0,  # no backoff in tests
    )

    order = await service.create_order(product_ids=["sku-1"], amount=10.0)
    repo.fail_first_n = 2  # next two saves will fail

    updated = await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED)

    assert updated.state == OrderState.PENDING_PAYMENT
    assert repo.fail_first_n == 0  # both failures consumed


async def test_process_event_raises_after_max_retries() -> None:
    """If the repo keeps failing, process_event eventually gives up."""
    repo = _FlakyOrderRepo(fail_first_n=0)
    service = OrderService(
        order_repository=repo,
        support_ticket_repository=InMemorySupportTicketRepository(),
        idempotency_store=InMemoryIdempotencyStore(),
        max_concurrency_retries=3,
        retry_base_delay_seconds=0.0,
    )

    order = await service.create_order(product_ids=["sku-1"], amount=10.0)
    repo.fail_first_n = 99  # always fail

    with pytest.raises(ConcurrencyError):
        await service.process_event(order.id, OrderEvent.NO_VERIFICATION_NEEDED)

    assert repo.fail_first_n == 96  # 3 attempts consumed
