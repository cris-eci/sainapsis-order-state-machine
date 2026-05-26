"""Tests for GET /orders and GET /orders/{id}."""

from __future__ import annotations

from uuid import uuid4

from fastapi.testclient import TestClient


def _create_order(client: TestClient) -> dict:
    response = client.post("/orders", json={"product_ids": ["sku-1"], "amount": 50.0})
    return response.json()


def test_get_order_returns_order(client: TestClient) -> None:
    created = _create_order(client)

    response = client.get(f"/orders/{created['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]
    assert response.json()["state"] == "Pending"


def test_get_order_reflects_state_after_event(client: TestClient) -> None:
    created = _create_order(client)

    client.post(
        f"/orders/{created['id']}/events",
        json={"event": "noVerificationNeeded"},
    )
    response = client.get(f"/orders/{created['id']}")

    assert response.json()["state"] == "PendingPayment"
    assert response.json()["version"] == 1
    assert len(response.json()["events"]) == 1


def test_get_unknown_order_returns_404(client: TestClient) -> None:
    response = client.get(f"/orders/{uuid4()}")

    assert response.status_code == 404
    assert response.json()["error"] == "order_not_found"


def test_get_order_malformed_uuid_returns_422(client: TestClient) -> None:
    response = client.get("/orders/not-a-uuid")

    assert response.status_code == 422


def test_list_orders_empty(client: TestClient) -> None:
    response = client.get("/orders")

    assert response.status_code == 200
    assert response.json() == []


def test_list_orders_returns_created(client: TestClient) -> None:
    a = _create_order(client)
    b = _create_order(client)

    response = client.get("/orders")

    assert response.status_code == 200
    ids = {item["id"] for item in response.json()}
    assert ids == {a["id"], b["id"]}
