"""Exhaustive tests for the order state machine.

These tests are data-driven: rather than hard-coding every (state, event) combination, we derive
the valid set from ``TRANSITIONS`` and the universal-cancel rule, then assert that *every other
combination* raises ``InvalidTransitionError``. This keeps the suite honest if the transition
table is ever modified.
"""

from __future__ import annotations

import pytest

from app.domain.enums import OrderEvent, OrderState
from app.domain.exceptions import InvalidTransitionError
from app.domain.state_machine import NON_CANCELLABLE_STATES, TRANSITIONS, transition


def _is_valid(state: OrderState, event: OrderEvent) -> bool:
    """Return True if ``(state, event)`` is a valid transition."""
    if (state, event) in TRANSITIONS:
        return True
    return event is OrderEvent.ORDER_CANCELLED_BY_USER and state not in NON_CANCELLABLE_STATES


# 1. Implicit transitions: every entry in TRANSITIONS its target.


@pytest.mark.parametrize(
    ("state", "event", "expected"),
    [(state, event, target) for (state, event), target in TRANSITIONS.items()],
    ids=lambda value: value.value if isinstance(value, OrderState | OrderEvent) else str(value),
)
def test_explicit_transitions(state: OrderState, event: OrderEvent, expected: OrderState) -> None:
    assert transition(state, event) == expected


# 2. Universal cancel: works from every non-cancellable state.


@pytest.mark.parametrize(
    "state",
    [s for s in OrderState if s not in NON_CANCELLABLE_STATES],
    ids=lambda s: s.value,
)
def test_universal_cancel_from_non_cancellable_states(state: OrderState) -> None:
    assert transition(state, OrderEvent.ORDER_CANCELLED_BY_USER) == OrderState.CANCELLED


# 3. Non-cancellable states reject the universal cancel.


@pytest.mark.parametrize("state", sorted(NON_CANCELLABLE_STATES), ids=lambda s: s.value)
def test_non_cancellable_states_reject_cancel(state: OrderState) -> None:
    with pytest.raises(InvalidTransitionError) as exc_info:
        transition(state, OrderEvent.ORDER_CANCELLED_BY_USER)
        assert exc_info.value.state == state
        assert exc_info.value.event == OrderEvent.ORDER_CANCELLED_BY_USER


# 4. Every (state, event) pair NOT in the valid set raises.
# INVALID PAIRS is the cartesian product of all states and events, minus the
# valid pairs from TRANSITIONS
_INVALID_PAIRS = [
    (state, event) for state in OrderState for event in OrderEvent if not _is_valid(state, event)
]


@pytest.mark.parametrize(
    ("state", "event"),
    _INVALID_PAIRS,
    ids=[f"{s.value}-{e.value}" for s, e in _INVALID_PAIRS],
)
def test_invalid_transitions_raise(state: OrderState, event: OrderEvent) -> None:
    with pytest.raises(InvalidTransitionError) as exc_info:
        transition(state, event)
        assert exc_info.value.state == state
        assert exc_info.value.event == event


# 5. Sanity check: the structural shape of the  state machine is what we think.


def test_state_machine_table_size() -> None:
    assert len(TRANSITIONS) == 14
    assert len(NON_CANCELLABLE_STATES) == 4
