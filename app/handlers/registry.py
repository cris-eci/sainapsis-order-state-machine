"""Handler types shared across the handlers package.

A handler is a plain async function invoked after an order has been
persisted in its new state. ``HandlerContext`` carries the collaborators
(repositories, clients) a handler may need.
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from app.domain.entities import Order


@dataclass(frozen=True)
class HandlerContext:
    """Dependencies passed to handlers at dispatch time.

    Adding a new collaborator (email client, metrics emitter, etc.)
    means extending this dataclass - handlers pull what they need.
    """

    support_tickets: Any  # SupportTicketRepository; Any avoids an import cycle
    rules: Any = None  # RuleRepository; None disables the rule engine


Handler = Callable[[Order, dict[str, Any], HandlerContext], Awaitable[None]]
