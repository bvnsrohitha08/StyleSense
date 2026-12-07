"""Focused tests for Phase 4C mock API endpoints (Assistant, Shopping, Wishlist, Calendar)."""

from __future__ import annotations

from pathlib import Path
import sys

from fastapi.testclient import TestClient
import pytest

MOCK_DIR = Path(__file__).resolve().parents[1]
if str(MOCK_DIR) not in sys.path:
    sys.path.insert(0, str(MOCK_DIR))

from main import create_mock_app  # noqa: E402
from state import mock_state  # noqa: E402


@pytest.fixture()
def client() -> TestClient:
    mock_state.reset()
    app = create_mock_app()
    return TestClient(app)


def _login(client: TestClient, email: str = "maya.demo@example.com") -> None:
    res = client.post(
        "/api/auth/login",
        json={"email": email, "password": "DemoPass!2026"},
    )
    assert res.status_code == 200, res.text


def test_phase4c_auth_guards(client: TestClient) -> None:
    for method, path in [
        ("GET", "/api/conversations"),
        ("POST", "/api/conversations"),
        ("GET", "/api/products/recommendations"),
        ("GET", "/api/wishlist"),
        ("GET", "/api/calendar/events"),
        ("POST", "/api/calendar/events"),
    ]:
        assert client.request(method, path).status_code == 401


def test_assistant_conversations_messages_and_isolation(client: TestClient) -> None:
    _login(client, "maya.demo@example.com")

    listed = client.get("/api/conversations")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1

    created = client.post(
        "/api/conversations",
        json={"title": "Office Capsule Planning"},
    )
    assert created.status_code == 201
    conv_id = created.json()["id"]
    assert created.json()["is_mock"] is True
    assert created.json()["source"] == "mock-simulated-assistant"

    # Empty or whitespace-only message rejected
    assert (
        client.post(
            f"/api/conversations/{conv_id}/messages",
            json={"content": "   "},
        ).status_code
        == 422
    )

    # Valid styling prompt referencing colors, work occasion, and comfort
    turn = client.post(
        f"/api/conversations/{conv_id}/messages",
        json={"content": "What color and fabric combination works best for office comfort?"},
    )
    assert turn.status_code == 201
    turn_body = turn.json()
    assert turn_body["is_mock"] is True
    assert turn_body["source"] == "mock-simulated-assistant"
    reply_text = turn_body["assistant_message"]["content"]
    assert "SIMULATED ASSISTANT" in reply_text
    assert "ivory" in reply_text.lower() or "linen" in reply_text.lower()

    history = client.get(f"/api/conversations/{conv_id}/messages")
    assert history.status_code == 200
    assert history.json()["total"] == 2
    assert [m["role"] for m in history.json()["items"]] == ["user", "assistant"]

    detail = client.get(f"/api/conversations/{conv_id}")
    assert detail.status_code == 200
    assert detail.json()["message_count"] == 2

    # Cross-user conversation isolation -> 404
    _login(client, "arjun.demo@example.com")
    assert client.get(f"/api/conversations/{conv_id}").status_code == 404
    assert (
        client.post(
            f"/api/conversations/{conv_id}/messages",
            json={"content": "Hi"},
        ).status_code
        == 404
    )
    assert client.get("/api/conversations/9999/messages").status_code == 404

    # Owner can delete; deleted conversation returns 404 afterward
    _login(client, "maya.demo@example.com")
    deleted = client.delete(f"/api/conversations/{conv_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/conversations/{conv_id}").status_code == 404


def test_shopping_catalog_filters_and_personalized_recommendations(
    client: TestClient,
) -> None:
    all_products = client.get("/api/products?limit=25&offset=0")
    assert all_products.status_code == 200
    catalog_body = all_products.json()
    assert catalog_body["total"] >= 20
    first_item = catalog_body["items"][0]
    assert first_item["currency"] == "INR"
    assert isinstance(first_item["price"], int)
    assert first_item["is_mock"] is True
    assert first_item["is_verified"] is False

    # Category + brand + INR minor-unit price filter
    filtered = client.get(
        "/api/products?category=top&brand_id=3&min_price=150000&max_price=400000&currency=INR"
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] >= 1
    assert all(p["category"] == "top" and p["brand_id"] == 3 for p in filtered.json()["items"])

    # Invalid price bounds
    assert (
        client.get("/api/products?min_price=500000&max_price=100000").status_code == 422
    )

    single = client.get("/api/products/1")
    assert single.status_code == 200
    assert single.json()["brand"] is not None
    assert client.get("/api/products/9999").status_code == 404

    _login(client, "maya.demo@example.com")
    recs = client.get("/api/products/recommendations?limit=5")
    assert recs.status_code == 200
    recs_body = recs.json()
    assert recs_body["is_mock"] is True
    assert recs_body["source"] == "mock-deterministic-shopping-engine"
    assert len(recs_body["items"]) == 5
    assert recs_body["items"][0]["match_score"] >= recs_body["items"][-1]["match_score"]


def test_wishlist_crud_duplicates_and_user_isolation(client: TestClient) -> None:
    _login(client, "maya.demo@example.com")

    initial = client.get("/api/wishlist")
    assert initial.status_code == 200
    assert [item["id"] for item in initial.json()["items"]] == [1, 5]

    # Duplicate rejected (409), invalid product rejected (404)
    assert client.post("/api/wishlist/1").status_code == 409
    assert client.post("/api/wishlist/9999").status_code == 404

    added = client.post("/api/wishlist/3")
    assert added.status_code == 201
    assert added.json()["item"]["id"] == 3
    assert added.json()["total_items"] == 3

    # Other user has separate wishlist and cannot remove maya's item 3
    _login(client, "arjun.demo@example.com")
    arjun_wishlist = client.get("/api/wishlist")
    assert arjun_wishlist.status_code == 200
    assert [item["id"] for item in arjun_wishlist.json()["items"]] == [10]
    assert client.delete("/api/wishlist/3").status_code == 404

    _login(client, "maya.demo@example.com")
    removed = client.delete("/api/wishlist/3")
    assert removed.status_code == 200
    assert removed.json()["total_items"] == 2


def test_calendar_events_crud_validation_and_outfit_ownership(
    client: TestClient,
) -> None:
    _login(client, "maya.demo@example.com")

    seeded = client.get("/api/calendar/events")
    assert seeded.status_code == 200
    assert seeded.json()["total"] == 1

    # Invalid date and reversed date range rejected
    assert (
        client.get("/api/calendar/events?start_date=2026-12-20&end_date=2026-12-01").status_code
        == 422
    )
    assert (
        client.post(
            "/api/calendar/events",
            json={
                "outfit_id": 1,
                "title": "Invalid Calendar Date",
                "event_date": "2026-02-30",
            },
        ).status_code
        == 422
    )

    # Cross-user outfit (id=2 belongs to demo-user-2) or missing outfit rejected
    assert (
        client.post(
            "/api/calendar/events",
            json={
                "outfit_id": 2,
                "title": "Cross-user outfit attempt",
                "event_date": "2026-12-15",
            },
        ).status_code
        == 404
    )

    created = client.post(
        "/api/calendar/events",
        json={
            "outfit_id": 1,
            "title": "Gallery Opening",
            "event_date": "2026-12-18",
            "occasion": "smart-casual",
            "notes": "Evening showcase",
        },
    )
    assert created.status_code == 201
    event_id = created.json()["id"]
    assert created.json()["outfit_name"] == "Studio Morning Look"

    ranged = client.get("/api/calendar/events?start_date=2026-12-15&end_date=2026-12-20")
    assert ranged.status_code == 200
    assert [ev["id"] for ev in ranged.json()["items"]] == [event_id]

    updated = client.patch(
        f"/api/calendar/events/{event_id}",
        json={"title": "Updated Gallery Evening", "notes": "Arrive by 18:30"},
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Updated Gallery Evening"

    # Cross-user access & update blocked
    _login(client, "arjun.demo@example.com")
    assert client.get(f"/api/calendar/events/{event_id}").status_code == 404
    assert client.delete(f"/api/calendar/events/{event_id}").status_code == 404

    _login(client, "maya.demo@example.com")
    assert client.delete(f"/api/calendar/events/{event_id}").status_code == 200
    assert client.get(f"/api/calendar/events/{event_id}").status_code == 404
