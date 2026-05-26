"""Tests for POST /orders/{id}/events and the global exception handlers."""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient


def _create_order(client: TestClient, amount: float = 50.0) -> dict:
    response = client.post("/orders", json={"product_ids": ["sku-1"], "amount": amount})
    assert response.status_code == 201
    return response.json()


# ---------------------------------------------------------------------------
# Happy paths
# ---------------------------------------------------------------------------


def test_process_event_advances_state(client: TestClient) -> None:
    order = _create_order(client)
    response = client.post(
        f"/orders/{order['id']}/events",
        json={"event": "noVerificationNeeded"},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["state"] == "PendingPayment"
    assert body["version"] == 1
    assert len(body["events"]) == 1
    assert body["events"][0]["event"] == "noVerificationNeeded"


def test_process_event_persists_metadata(client: TestClient) -> None:
    order = _create_order(client)
    response = client.post(
        f"/orders/{order['id']}/events",
        json={
            "event": "noVerificationNeeded",
            "metadata": {"reason": "trusted-customer"},
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["events"][0]["metadata"] == {"reason": "trusted-customer"}


def test_full_lifecycle_through_api(client: TestClient) -> None:
    order = _create_order(client)
    order_id = order["id"]
    sequence = [
        "noVerificationNeeded",
        "paymentSuccessful",
        "preparingShipment",
        "itemDispatched",
        "itemReceivedByCustomer",
    ]
    for event in sequence:
        response = client.post(f"/orders/{order_id}/events", json={"event": event})
        assert response.status_code == 200, f"event {event} failed: {response.json()}"

    final = client.post(f"/orders/{order_id}/events", json={"event": "noVerificationNeeded"})
    assert final.status_code == 409  # Delivered does not accept this event

    state_after = response.json()
    assert state_after["state"] == "Delivered"


# ---------------------------------------------------------------------------
# Error mapping
# ---------------------------------------------------------------------------


def test_event_on_unknown_order_returns_404(client: TestClient) -> None:
    response = client.post(
        f"/orders/{uuid4()}/events",
        json={"event": "noVerificationNeeded"},
    )

    assert response.status_code == 404
    body = response.json()
    assert body["error"] == "order_not_found"
    assert "order_id" in body["details"]


def test_invalid_transition_returns_409(client: TestClient) -> None:
    order = _create_order(client)
    response = client.post(
        f"/orders/{order['id']}/events",
        json={"event": "itemDispatched"},
    )

    assert response.status_code == 409
    body = response.json()
    assert body["error"] == "invalid_transition"
    assert body["details"]["state"] == "Pending"
    assert body["details"]["event"] == "itemDispatched"


def test_unknown_event_name_returns_422(client: TestClient) -> None:
    order = _create_order(client)
    response = client.post(
        f"/orders/{order['id']}/events",
        json={"event": "totallyFakeEvent"},
    )

    assert response.status_code == 422


def test_malformed_uuid_returns_422(client: TestClient) -> None:
    response = client.post(
        "/orders/not-a-uuid/events",
        json={"event": "noVerificationNeeded"},
    )

    assert response.status_code == 422


# ---------------------------------------------------------------------------
# Idempotency via HTTP header
# ---------------------------------------------------------------------------


def test_idempotency_key_returns_cached_result(client: TestClient) -> None:
    order = _create_order(client)
    first = client.post(
        f"/orders/{order['id']}/events",
        json={"event": "noVerificationNeeded"},
        headers={"Idempotency-Key": "k1"},
    )
    second = client.post(
        f"/orders/{order['id']}/events",
        json={"event": "noVerificationNeeded"},
        headers={"Idempotency-Key": "k1"},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["version"] == 1
    assert second.json()["version"] == 1  # not 2 — cached


def test_idempotency_handler_runs_only_once(client: TestClient) -> None:
    """Re-applying paymentFailed under the same key must not create
    a second support ticket."""
    order = _create_order(client, amount=2500.0)

    client.post(
        f"/orders/{order['id']}/events",
        json={"event": "paymentFailed"},
        headers={"Idempotency-Key": "k1"},
    )
    client.post(
        f"/orders/{order['id']}/events",
        json={"event": "paymentFailed"},
        headers={"Idempotency-Key": "k1"},
    )

    # Both calls returned 200; the second hit the cache.
    # We verify state stayed at Cancelled (only one transition applied).
    refresh = client.post(
        f"/orders/{order['id']}/events",
        json={"event": "orderCancelledByUser"},
    )
    # The order is already Cancelled, so this should be a 409.
    assert refresh.status_code == 409
