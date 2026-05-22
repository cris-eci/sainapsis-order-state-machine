"""Domain entities: Order and supporing value objects.
Pure python - no framework dependencies. Pydantic models live at the API boundary (handlers/schemas)
and translate to/from these entities.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

from app.domain.enums import OrderEvent, OrderState


@dataclass(frozen=True)
class OrderEventLog:
    """Inmutable record of a single event applied to an order.
    A logged eent is a historical fact and must not change after creation.
    """

    event: OrderEvent
    from_state: OrderState
    to_state: OrderState
    occurred_at: datetime
    metadata: dict[str, Any] = field(default_factory=dict)  # you must clarify this


@dataclass
class Order:
    """Order aggregate root.

    Mutable: state transitions and the audit log update the entity in place.
    Equality and hashing follow dataclass defaults (compare all fields);
    callers that need identity-based equality should compare order_id.
    """

    id: UUID
    state: OrderState
    product_ids: list[str]
    amount: float
    created_at: datetime
    updated_at: datetime
    version: int = 0
    events: list[OrderEventLog] = field(default_factory=list)  # you must clarify this

    @classmethod
    def create(cls, product_ids: list[str], amount: float) -> "Order":
        """Build a new ordder in the initial Pending state.
        Encapsulates id generation, default state, and timestamps so the
        service layer doesn ot need to know these implementation details.
        Factory method pattern.
        """
        now = datetime.now(UTC)
        return cls(
            id=uuid4(),
            state=OrderState.PENDING,
            product_ids=list(product_ids),
            amount=amount,
            created_at=now,
            updated_at=now,
            version=0,
            events=[],
        )
