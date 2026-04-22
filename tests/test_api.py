"""Tests for the FastAPI app."""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from auction.api import app, book


@pytest.fixture(autouse=True)
def reset_book() -> Iterator[None]:
    """Reset the global OrderBook between tests.

    Uses the public `cancel` method rather than poking at internal state.
    """
    for order_id in [o.id for o in book.list_open()]:
        book.cancel(order_id)
    yield
    for order_id in [o.id for o in book.list_open()]:
        book.cancel(order_id)


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_full_loop(client: TestClient) -> None:
    # Two bids, two asks: zip should produce two matches at [10, 4] and [8, 6].
    r = client.post("/orders", json={"user_id": "alice", "side": "buy", "price": 10.0})
    assert r.status_code == 200

    r = client.post("/orders", json={"user_id": "bob", "side": "buy", "price": 8.0})
    assert r.status_code == 200

    r = client.post("/orders", json={"user_id": "carol", "side": "sell", "price": 4.0})
    assert r.status_code == 200

    r = client.post("/orders", json={"user_id": "dave", "side": "sell", "price": 6.0})
    assert r.status_code == 200

    # Four orders open.
    r = client.get("/orders")
    assert r.status_code == 200
    orders = r.json()
    assert len(orders["bids"]) == 2
    assert len(orders["asks"]) == 2
    # Sort order: bids descending, asks ascending.
    assert orders["bids"][0]["price"] == 10.0
    assert orders["bids"][1]["price"] == 8.0
    assert orders["asks"][0]["price"] == 4.0
    assert orders["asks"][1]["price"] == 6.0

    # Clear.
    r = client.post("/clear")
    assert r.status_code == 200
    result = r.json()
    assert len(result["matches"]) == 2
    assert result["total_spread"] == (10.0 - 4.0) + (8.0 - 6.0)
    assert result["unmatched_bids"] == 0
    assert result["unmatched_asks"] == 0

    # Matched orders should be gone.
    r = client.get("/orders")
    orders = r.json()
    assert orders["bids"] == []
    assert orders["asks"] == []


def test_cancel_not_found(client: TestClient) -> None:
    r = client.delete("/orders/00000000-0000-0000-0000-000000000000")
    assert r.status_code == 404


def test_cancel_success(client: TestClient) -> None:
    r = client.post("/orders", json={"user_id": "a", "side": "buy", "price": 5.0})
    order_id = r.json()["id"]

    r = client.delete(f"/orders/{order_id}")
    assert r.status_code == 200
    assert r.json()["id"] == order_id

    r = client.get("/orders")
    assert r.json()["bids"] == []


def test_clear_partial(client: TestClient) -> None:
    """Three bids and three asks, but only two match."""
    for price in (10.0, 8.0, 5.0):
        r = client.post("/orders", json={"user_id": "b", "side": "buy", "price": price})
        assert r.status_code == 200
    for price in (4.0, 6.0, 9.0):
        r = client.post("/orders", json={"user_id": "s", "side": "sell", "price": price})
        assert r.status_code == 200

    r = client.post("/clear")
    result = r.json()
    assert len(result["matches"]) == 2
    assert result["total_spread"] == 8.0
    assert result["unmatched_bids"] == 1
    assert result["unmatched_asks"] == 1

    # The surviving bid should be price 5, the surviving ask price 9.
    r = client.get("/orders")
    orders = r.json()
    assert len(orders["bids"]) == 1
    assert orders["bids"][0]["price"] == 5.0
    assert len(orders["asks"]) == 1
    assert orders["asks"][0]["price"] == 9.0


def test_clear_empty_book(client: TestClient) -> None:
    r = client.post("/clear")
    assert r.status_code == 200
    assert r.json() == {
        "matches": [],
        "total_spread": 0.0,
        "unmatched_bids": 0,
        "unmatched_asks": 0,
    }


def test_invalid_price_rejected(client: TestClient) -> None:
    """Price must be > 0 per the Pydantic schema."""
    r = client.post("/orders", json={"user_id": "a", "side": "buy", "price": 0.0})
    assert r.status_code == 422
    r = client.post("/orders", json={"user_id": "a", "side": "buy", "price": -1.0})
    assert r.status_code == 422


def test_invalid_side_rejected(client: TestClient) -> None:
    r = client.post("/orders", json={"user_id": "a", "side": "hold", "price": 5.0})
    assert r.status_code == 422
