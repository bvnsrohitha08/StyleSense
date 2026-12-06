"""Focused tests for Phase 4B mock API endpoints (Style DNA, Preferences, Closet, Outfits)."""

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


def test_public_catalogs_and_auth_guards(client: TestClient) -> None:
    aes_res = client.get("/api/aesthetics?limit=5&offset=0")
    assert aes_res.status_code == 200
    aes_data = aes_res.json()
    assert aes_data["total"] == 8
    assert len(aes_data["items"]) == 5

    brand_res = client.get("/api/brands?search=fab")
    assert brand_res.status_code == 200
    assert brand_res.json()["total"] == 1
    assert brand_res.json()["items"][0]["name"] == "Fabindia"

    for method, path in [
        ("GET", "/api/style-dna"),
        ("GET", "/api/preferences"),
        ("GET", "/api/closet"),
        ("GET", "/api/outfits"),
        ("POST", "/api/outfits/generate"),
    ]:
        res = client.request(method, path)
        assert res.status_code == 401


def test_style_dna_get_update_and_invalid_aesthetic(client: TestClient) -> None:
    _login(client)

    initial = client.get("/api/style-dna")
    assert initial.status_code == 200
    assert initial.json()["user_id"] == "demo-user-1"
    assert len(initial.json()["aesthetic_ids"]) >= 1

    updated = client.put(
        "/api/style-dna",
        json={
            "user_type": "creator",
            "preferred_colors": ["Olive", "ivory", "OLIVE"],
            "style_description": "Relaxed structured silhouettes",
            "aesthetic_ids": [1, 3, 1],
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["user_type"] == "creator"
    assert body["preferred_colors"] == ["Olive", "ivory"]
    assert body["aesthetic_ids"] == [1, 3]
    assert len(body["aesthetics"]) == 2

    invalid = client.put(
        "/api/style-dna",
        json={"aesthetic_ids": [999]},
    )
    assert invalid.status_code == 404


def test_preferences_and_budget_validation(client: TestClient) -> None:
    _login(client)

    get_res = client.get("/api/preferences")
    assert get_res.status_code == 200
    assert get_res.json()["currency"] == "INR"

    bad_range = client.put(
        "/api/preferences",
        json={
            "preferred_fabrics": ["cotton"],
            "preferred_fit": "relaxed",
            "comfort_preferences": ["breathable"],
            "budget_min": 5000,
            "budget_max": 2000,
            "currency": "inr",
        },
    )
    assert bad_range.status_code == 422

    neg_budget = client.put(
        "/api/preferences",
        json={"budget_min": -100, "budget_max": 1000},
    )
    assert neg_budget.status_code == 422

    ok_res = client.put(
        "/api/preferences",
        json={
            "preferred_fabrics": ["Linen", "cotton", "linen"],
            "preferred_fit": "tailored",
            "comfort_preferences": {"breathability": "high", "soft_waistband": True},
            "budget_min": 150000,
            "budget_max": 600000,
            "currency": "inr",
            "brand_ids": [2, 4],
        },
    )
    assert ok_res.status_code == 200
    ok_body = ok_res.json()
    assert ok_body["preferred_fabrics"] == ["Linen", "cotton"]
    assert ok_body["comfort_preferences"]["breathability"] == "high"
    assert ok_body["brand_ids"] == [2, 4]
    assert len(ok_body["selected_brands"]) == 2

    brands_res = client.put("/api/preferences/brands", json={"brand_ids": [1, 5]})
    assert brands_res.status_code == 200
    assert brands_res.json()["brand_ids"] == [1, 5]

    bad_brand = client.put("/api/preferences/brands", json={"brand_ids": [9999]})
    assert bad_brand.status_code == 404


def test_closet_crud_filtering_isolation_and_soft_delete(client: TestClient) -> None:
    _login(client, "maya.demo@example.com")

    # Seeded items 1, 2, 3 are active for demo-user-1; item 4 is inactive; 5, 6 belong to demo-user-2
    list_res = client.get("/api/closet")
    assert list_res.status_code == 200
    assert list_res.json()["total"] == 3

    filtered = client.get("/api/closet?category=top&tag=work")
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["name"] == "Ivory Linen Shirt"

    # Cross-user and inactive isolation -> 404
    assert client.get("/api/closet/4").status_code == 404
    assert client.get("/api/closet/5").status_code == 404

    # Mass-assignment of user_id rejected
    extra_field = client.post(
        "/api/closet",
        json={
            "user_id": "demo-user-2",
            "name": "Hijacked Item",
            "category": "top",
            "color": "black",
            "fabric": "cotton",
        },
    )
    assert extra_field.status_code == 422

    created = client.post(
        "/api/closet",
        json={
            "name": "Olive Utility Jacket",
            "category": "outerwear",
            "color": "olive",
            "fabric": "twill",
            "brand_id": 1,
            "size": "M",
            "tags": ["travel", "layering"],
        },
    )
    assert created.status_code == 201
    created_item = created.json()
    item_id = created_item["id"]
    assert created_item["user_id"] == "demo-user-1"
    assert created_item["brand_name"] is not None

    patched = client.patch(
        f"/api/closet/{item_id}",
        json={"color": "forest green", "tags": ["autumn"]},
    )
    assert patched.status_code == 200
    assert patched.json()["color"] == "forest green"
    assert patched.json()["tags"] == ["autumn"]

    deleted = client.delete(f"/api/closet/{item_id}")
    assert deleted.status_code == 200
    assert deleted.json()["is_active"] is False
    assert client.get(f"/api/closet/{item_id}").status_code == 404


def test_outfits_generation_validation_and_feedback(client: TestClient) -> None:
    _login(client, "maya.demo@example.com")

    generated = client.post(
        "/api/outfits/generate",
        json={"occasion": "office", "max_items": 3, "is_saved": False},
    )
    assert generated.status_code == 201
    outfit = generated.json()
    assert outfit["is_mock"] is True
    assert outfit["source"] == "mock-deterministic-engine"
    assert len(outfit["clothing_item_ids"]) >= 1
    outfit_id = outfit["id"]

    # Reject duplicate, inactive, and cross-user clothing items
    assert (
        client.post(
            "/api/outfits/generate",
            json={"clothing_item_ids": [1, 1]},
        ).status_code
        == 409
    )
    assert (
        client.post(
            "/api/outfits/generate",
            json={"clothing_item_ids": [4]},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/outfits/generate",
            json={"clothing_item_ids": [5]},
        ).status_code
        == 404
    )

    saved = client.patch(
        f"/api/outfits/{outfit_id}",
        json={"is_saved": True, "name": "Curated Office Look"},
    )
    assert saved.status_code == 200
    assert saved.json()["is_saved"] is True
    assert saved.json()["name"] == "Curated Office Look"

    saved_list = client.get("/api/outfits?saved_only=true")
    assert saved_list.status_code == 200
    assert any(entry["id"] == outfit_id for entry in saved_list.json()["items"])

    bad_rating = client.post(
        f"/api/outfits/{outfit_id}/feedback",
        json={"rating": 6, "comments": "Too high"},
    )
    assert bad_rating.status_code == 422

    fb = client.post(
        f"/api/outfits/{outfit_id}/feedback",
        json={"rating": 5, "comments": "Clean color palette."},
    )
    assert fb.status_code == 200
    assert fb.json()["feedback"]["rating"] == 5
    assert fb.json()["outfit"]["feedback"]["rating"] == 5

    seeded = client.get("/api/outfits/1")
    assert seeded.status_code == 200
    assert seeded.json()["feedback"]["rating"] == 5

    # Cross-user outfit access blocked
    _login(client, "arjun.demo@example.com")
    assert client.get(f"/api/outfits/{outfit_id}").status_code == 404
