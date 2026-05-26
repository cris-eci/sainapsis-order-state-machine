"""Tests for POST /orders."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_create_order_returns_201_with_pending_state(client: TestClient) -> None:
    response = client.post(
        "/orders",
        json={"product_ids": ["sku-1", "sku-2"], "amount": 49.99},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["state"] == "Pending"
    assert body["product_ids"] == ["sku-1", "sku-2"]
    assert body["amount"] == 49.99
    assert body["version"] == 0
    assert body["events"] == []
    assert "id" in body
    assert "created_at" in body


def test_create_order_rejects_empty_product_ids(client: TestClient) -> None:
    response = client.post("/orders", json={"product_ids": [], "amount": 10.0})

    assert response.status_code == 422


def test_create_order_rejects_zero_amount(client: TestClient) -> None:
    response = client.post(
        "/orders",
        json={"product_ids": ["sku-1"], "amount": 0},
    )

    assert response.status_code == 422


def test_create_order_rejects_negative_amount(client: TestClient) -> None:
    response = client.post(
        "/orders",
        json={"product_ids": ["sku-1"], "amount": -5.0},
    )

    assert response.status_code == 422


def test_create_order_rejects_missing_field(client: TestClient) -> None:
    response = client.post("/orders", json={"amount": 10.0})

    assert response.status_code == 422


def test_create_orders_have_distinct_ids(client: TestClient) -> None:
    first = client.post("/orders", json={"product_ids": ["sku-1"], "amount": 10.0}).json()
    second = client.post("/orders", json={"product_ids": ["sku-1"], "amount": 10.0}).json()

    assert first["id"] != second["id"]
