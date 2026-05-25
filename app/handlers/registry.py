"""Event handler registry — extensibility point.
Handlers register themselves with the ``@on(event)`` decorator. The
``dispatch`` coroutine fans out to every handler bound to an event after
the order has been persisted in its new state.
This is the seam that satisfies the spec's extensibility requirement:
new business rules are added by writing a new handler module and
importing it; the service never changes.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from app.domain.entities import Order
from app.domain.enums import OrderEvent


@dataclass(frozen=True)
class HandlerContext:
    """Dependencies passed to handlers at dispatch time.

    Adding a new collaborator (email client, metrics emitter, etc.)
    means extending this dataclass — handlers pull what they need.
    """

    support_tickets: Any  # SupportTicketRepository; Any to avoid an import cycle


Handler = Callable[[Order, dict[str, Any], HandlerContext], Awaitable[None]]

_REGISTRY: dict[OrderEvent, list[Handler]] = defaultdict(list)


def on(event: OrderEvent) -> Callable[[Handler], Handler]:
    """Decorator that registers ``handler`` to fire when ``event`` occurs."""

    def decorator(handler: Handler) -> Handler:
        _REGISTRY[event].append(handler)
        return handler

    return decorator


async def dispatch(
    event: OrderEvent,
    order: Order,
    metadata: dict[str, Any],
    context: HandlerContext,
) -> None:
    """Invoke every handler registered for ``event``, in registration order."""
    for handler in _REGISTRY.get(event, ()):
        await handler(order, metadata, context)


def _clear_registry_for_tests() -> None:
    """Wipe the registry. Tests use this to isolate handler registration."""
    _REGISTRY.clear()
