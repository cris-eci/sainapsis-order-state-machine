"""Order state machine.

The single source of truth for valid (state, event) -> state transitions.
Pure Python; no framework dependencies. Service layer calls ``transition``
to compute the next state when applying an event to an order.
"""

from __future__ import annotations

from app.domain.enums import OrderEvent, OrderState
from app.domain.exceptions import InvalidTransitionError

"""States that reject the universal ``orderCancelledByUser`` rule.

Delivered and Returned still have forward paths (returns, refunds);
they simply cannot be cancelled by the user once shipping is complete.
Refunded and Cancelled have no outbound transitions at all.
"""

NON_CANCELLABLE_STATES: frozenset[OrderState] = frozenset(
    {
        OrderState.DELIVERED,
        OrderState.RETURNED,
        OrderState.REFUNDED,
        OrderState.CANCELLED,
    }
)


"""Explicit (state, event) -> next_state map.

Universal-cancel transitions are NOT listed here; they are encoded as a rule
inside :func:`transition` so adding a future non-terminal state
automatically inherits the cancel path.
"""
TRANSITIONS: dict[tuple[OrderState, OrderEvent], OrderState] = {
    # from pending
    (OrderState.PENDING, OrderEvent.PENDING_BIOMETRICAL_VERIFICATION): OrderState.ON_HOLD,
    (OrderState.PENDING, OrderEvent.NO_VERIFICATION_NEEDED): OrderState.PENDING_PAYMENT,
    (OrderState.PENDING, OrderEvent.PAYMENT_FAILED): OrderState.CANCELLED,
    (OrderState.PENDING, OrderEvent.ORDER_CANCELLED): OrderState.CANCELLED,
    # from on hold
    (
        OrderState.ON_HOLD,
        OrderEvent.BIOMETRICAL_VERIFICATION_SUCCESSFUL,
    ): OrderState.PENDING_PAYMENT,
    (OrderState.ON_HOLD, OrderEvent.VERIFICATION_FAILED): OrderState.CANCELLED,
    # forward path
    (OrderState.PENDING_PAYMENT, OrderEvent.PAYMENT_SUCCESSFUL): OrderState.CONFIRMED,
    (OrderState.CONFIRMED, OrderEvent.PREPARING_SHIPMENT): OrderState.PROCESSING,
    (OrderState.PROCESSING, OrderEvent.ITEM_DISPATCHED): OrderState.SHIPPED,
    (OrderState.SHIPPED, OrderEvent.ITEM_RECEIVED_BY_CUSTOMER): OrderState.DELIVERED,
    (OrderState.SHIPPED, OrderEvent.DELIVERY_ISSUE): OrderState.ON_HOLD,
    # returns and refunds
    (OrderState.DELIVERED, OrderEvent.RETURN_INITIATED_BY_CUSTOMER): OrderState.RETURNING,
    (OrderState.RETURNING, OrderEvent.ITEM_RECEIVED_BACK): OrderState.RETURNED,
    (OrderState.RETURNED, OrderEvent.REFUND_PROCESSED): OrderState.REFUNDED,
}


def transition(state: OrderState, event: OrderEvent) -> OrderState:
    """Compute the next state for an order in ``state`` receiving ``event``.
    Raises:class:`InvalidTransitionError` when the pair has no valid
    transition. Encodes two rules:

    1. Any explicit entry in ``TRANSITIONS`` wins.
    2. ``orderCancelledByUser`` applied to any non-terminal state yields
    ``Cancelled``.
    """

    next_state = TRANSITIONS.get((state, event))

    if next_state is not None:
        return next_state

    if event is OrderEvent.ORDER_CANCELLED_BY_USER and state not in NON_CANCELLABLE_STATES:
        return OrderState.CANCELLED
    raise InvalidTransitionError(state, event)
