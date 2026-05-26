"""Dependency providers for FastAPI's Depends() system.

Singletons live at module level so the same in-memory repositories are
reused across requests. In tests, ``app.dependency_overrides`` swaps
``get_order_service`` for a fresh one per test. It is for dependency injection.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import Depends

from app.handlers import payment_failed_handler  # noqa: F401  -- triggers registration
from app.repositories.idempotency_store import (
    IdempotencyStore,
    InMemoryIdempotencyStore,
)
from app.repositories.in_memory import InMemoryOrderRepository
from app.repositories.support_ticket_repository import (
    InMemorySupportTicketRepository,
    SupportTicketRepository,
)
from app.services.order_service import OrderService

_order_repository = InMemoryOrderRepository()
_support_ticket_repository: SupportTicketRepository = InMemorySupportTicketRepository()
_idempotency_store: IdempotencyStore = InMemoryIdempotencyStore()
_order_service = OrderService(
    order_repository=_order_repository,
    support_ticket_repository=_support_ticket_repository,
    idempotency_store=_idempotency_store,
)


def get_order_service() -> OrderService:
    """Return the process-wide OrderService singleton."""
    return _order_service


def get_support_ticket_repository() -> SupportTicketRepository:
    """Expose the ticket repository (used by tests + future endpoints)."""
    return _support_ticket_repository


OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
