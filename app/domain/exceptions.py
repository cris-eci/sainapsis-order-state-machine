"""Domain-layer exceptions.

Pure pyton - no framework dependencies. The handler layer is responsible for translating these into
HTTP status codes. The service layer raises them when business invariants are violated.
"""

from __future__ import annotations

from uuid import UUID

from app.domain.enums import OrderEvent, OrderState


class DomainError(Exception):
    """Base class for all domain-layer errors.
    Catch this at the handler layer as a fallthrough when a more specific subclass does not match.
    """


class InvalidTransitionError(DomainError):
    """Raised when an event cannot be applied to an order in its current state.
    Carries the offending (state, event) pair so handlers can produce a descriptive 400 response
    and tests can assert on the exact mismatch.
    """

    def __init__(self, state: OrderState, event: OrderEvent) -> None:
        self.state = state
        self.event = event
        super().__init__(f"Event {event.value!r} is not valid from state {state.value!r}")


class OrderNotFoundError(DomainError):
    """Raises when a repository lookup for an order id return nothing.
    Maps to HTTP 404 at the handler layer.
    """

    def __init__(self, order_id: UUID) -> None:
        self.order_id = order_id
        super().__init__(f"Order with id {order_id} not found")


class ConcurrencyError(DomainError):
    """Raised when an optimistic-lock version check fails on save.
    Maps to HTTP 409 at the handler layer. Signals the caller's view of the order is stale and
    they should re-read before retrying.
    """

    def __init__(self, order_id: UUID, expected_version: int, actual_version: int) -> None:
        self.order_id = order_id
        self.expected_version = expected_version
        self.actual_version = actual_version
        super().__init__(
            f"Order {order_id} version mismatch: Expected {expected_version}, got {actual_version}"
        )
