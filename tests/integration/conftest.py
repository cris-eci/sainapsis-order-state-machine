"""Shared fixtures for integration tests."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_order_service
from app.main import app
from app.repositories.idempotency_store import InMemoryIdempotencyStore
from app.repositories.in_memory import InMemoryOrderRepository
from app.repositories.support_ticket_repository import InMemorySupportTicketRepository
from app.services.order_service import OrderService


@pytest.fixture
def client() -> Iterator[TestClient]:
    """A TestClient backed by fresh in-memory repositories.

    Each test gets isolated storage - overriding the dependency means
    we never touch the module-level singletons used in production.
    """
    fresh_service = OrderService(
        order_repository=InMemoryOrderRepository(),
        support_ticket_repository=InMemorySupportTicketRepository(),
        idempotency_store=InMemoryIdempotencyStore(),
    )
    app.dependency_overrides[get_order_service] = lambda: fresh_service
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
