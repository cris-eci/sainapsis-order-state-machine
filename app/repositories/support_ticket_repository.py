"""SupportTicketRepository — port for downstream ticket-system integration.
Defined as an ABC so handlers depend on the abstraction, not on the
in-memory implementation. In production this would back onto Zendesk,
Jira, ServiceNow, etc.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4


@dataclass(frozen=True)
class SupportTicket:
    """A ticket raised by a handler when an order needs human attention."""

    order_id: UUID
    reason: str
    metadata: dict[str, Any] = field(default_factory=dict)
    id: UUID = field(default_factory=uuid4)
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class SupportTicketRepository(ABC):
    """Persistence port for SupportTicket."""

    @abstractmethod
    async def save(self, ticket: SupportTicket) -> None: ...

    @abstractmethod
    async def list_for_order(self, order_id: UUID) -> list[SupportTicket]: ...


class InMemorySupportTicketRepository(SupportTicketRepository):
    """In-memory implementation for tests and the assessment runtime."""

    def __init__(self) -> None:
        self._tickets: list[SupportTicket] = []

    async def save(self, ticket: SupportTicket) -> None:
        self._tickets.append(ticket)

    async def list_for_order(self, order_id: UUID) -> list[SupportTicket]:
        return [t for t in self._tickets if t.order_id == order_id]
