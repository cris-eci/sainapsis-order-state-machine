"""Dependency providers for FastAPI's Depends() system.

Singletons live at module level so the same repositories are reused
across requests (essential for in-memory storage to persist between
calls in tests; harmless for DynamoDB).

The storage backend is selected at import time by the ``STORAGE_BACKEND``
environment variable: ``memory`` (default) for tests and local dev,
``dynamodb`` for Lambda.
"""

from __future__ import annotations

import os
from typing import Annotated

from fastapi import Depends

from app.repositories.base import OrderRepository
from app.repositories.idempotency_store import (
    IdempotencyStore,
    InMemoryIdempotencyStore,
)
from app.repositories.in_memory import InMemoryOrderRepository
from app.repositories.rule_repository import InMemoryRuleRepository, RuleRepository
from app.repositories.support_ticket_repository import (
    InMemorySupportTicketRepository,
    SupportTicketRepository,
)
from app.services.order_service import OrderService

Repositories = tuple[OrderRepository, SupportTicketRepository, IdempotencyStore, RuleRepository]


def _build_repositories() -> Repositories:
    backend = os.getenv("STORAGE_BACKEND", "memory").lower()
    if backend == "dynamodb":
        from app.repositories.dynamodb.idempotency_store import DynamoDBIdempotencyStore
        from app.repositories.dynamodb.order_repository import DynamoDBOrderRepository
        from app.repositories.dynamodb.rule_repository import DynamoDBRuleRepository
        from app.repositories.dynamodb.support_ticket_repository import (
            DynamoDBSupportTicketRepository,
        )

        endpoint_url = os.getenv("DYNAMODB_ENDPOINT_URL") or None
        return (
            DynamoDBOrderRepository(
                table_name=os.environ["DYNAMODB_ORDERS_TABLE"],
                endpoint_url=endpoint_url,
            ),
            DynamoDBSupportTicketRepository(
                table_name=os.environ["DYNAMODB_TICKETS_TABLE"],
                endpoint_url=endpoint_url,
            ),
            DynamoDBIdempotencyStore(
                table_name=os.environ["DYNAMODB_IDEMPOTENCY_TABLE"],
                endpoint_url=endpoint_url,
            ),
            DynamoDBRuleRepository(
                table_name=os.environ["DYNAMODB_RULES_TABLE"],
                endpoint_url=endpoint_url,
            ),
        )

    if backend != "memory":
        raise ValueError(f"Unknown STORAGE_BACKEND: {backend!r}")

    return (
        InMemoryOrderRepository(),
        InMemorySupportTicketRepository(),
        InMemoryIdempotencyStore(),
        InMemoryRuleRepository(),
    )


(
    _order_repository,
    _support_ticket_repository,
    _idempotency_store,
    _rule_repository,
) = _build_repositories()
_order_service = OrderService(
    order_repository=_order_repository,
    support_ticket_repository=_support_ticket_repository,
    idempotency_store=_idempotency_store,
    rule_repository=_rule_repository,
)


def get_order_service() -> OrderService:
    """Return the process-wide OrderService singleton."""
    return _order_service


def get_support_ticket_repository() -> SupportTicketRepository:
    """Expose the ticket repository (used by tests + future endpoints)."""
    return _support_ticket_repository


OrderServiceDep = Annotated[OrderService, Depends(get_order_service)]
