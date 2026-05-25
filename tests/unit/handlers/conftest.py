"""Test-scoped fixtures for handler tests.
Wipes the global handler registry around each test so handlers
registered by one test do not bleed into others.
"""

from __future__ import annotations

from collections.abc import Iterator

import pytest  

from app.handlers.registry import _REGISTRY, _clear_registry_for_tests


@pytest.fixture(autouse=True)
def isolate_registry() -> Iterator[None]:
    snapshot = {event: list(handlers) for event, handlers in _REGISTRY.items()}
    _clear_registry_for_tests()
    yield
    _clear_registry_for_tests()
    for event, handlers in snapshot.items():
        _REGISTRY[event].extend(handlers)
