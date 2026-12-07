"""Mocked HTTP integration tests for Backend->AI adapter, vision auth, transactions, and 8-feature E2E."""

from __future__ import annotations

import base64
from collections.abc import Generator
from pathlib import Path
from unittest.mock import patch

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import httpx
import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import BACKEND_DIR, settings
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_db
from app.main import create_app
from app.modules.assistant.models import Message
from app.modules.preferences.models import Brand
from app.modules.shopping.repository import upsert_product
from app.modules.style_dna.models import Aesthetic
from app.services.database_service import transaction_scope

_TEST_JWT_SECRET = "stylesense-integration-jwt-secret-key-at-least-32"


def _png_data_url() -> str:
    return "data:image/png;base64," + base64.b64encode(b"\x89PNG\r\n\x1a\npayload").decode("ascii")


def _setup_app(tmp_path: Path) -> tuple[TestClient, sessionmaker[Session], Engine, dict[str, int]]:
    temp_db = tmp_path / "ai_integration.db"
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    session_factory = create_session_factory(engine)

    db = session_factory()
    try:
        with transaction_scope(db):
            aes = Aesthetic(name="Minimalist", description="Clean tailoring")
            brand = Brand(name="Uniqlo")
            db.add_all([aes, brand])
            db.flush()
            real_prod = upsert_product(
                db,
                name="Verified Merino Knit",
                category="top",
                product_url="https://retailer.invalid/merino-knit",
                brand_id=brand.id,
                price=299900,
                currency="INR",
                source="verified_partner",
            )
            demo_prod = upsert_product(
                db,
                name="Demo Example Shirt",
                category="top",
                product_url="https://example.com/demo-shirt",
                brand_id=brand.id,
                price=199900,
                currency="INR",
                source="demo_catalog",
            )
            ids = {
                "aesthetic_id": aes.id,
                "brand_id": brand.id,
                "real_product_id": real_prod.id,
                "demo_product_id": demo_prod.id,
            }
    finally:
        db.close()

    app = create_app()

    def _override_get_db() -> Generator[Session, None, None]:
        session = session_factory()
        try:
            yield session
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    app.dependency_overrides[get_db] = _override_get_db
    return TestClient(app), session_factory, engine, ids


def _register_and_login(client: TestClient, name: str, email: str, password: str) -> dict[str, str]:
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": name, "email": email, "password": password},
    )
    assert reg.status_code == 201, reg.text
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_backend_to_ai_adapter_success_retry_and_error_paths(tmp_path: Path) -> None:
    """Verify HTTP AI adapter mapping, retry deduplication, and explicit failure handling."""
    client, session_factory, engine, _ = _setup_app(tmp_path)
    captured_requests: list[tuple[str, dict, dict]] = []

    def _make_mock_client(mode: str):
        def _handler(request: httpx.Request) -> httpx.Response:
            captured_requests.append(
                (
                    str(request.url),
                    dict(request.headers),
                    __import__("json").loads(request.content.decode("utf-8")),
                )
            )
            if mode == "timeout":
                raise httpx.ReadTimeout("upstream timed out", request=request)
            if mode == "connect_error":
                raise httpx.ConnectError("connection refused", request=request)
            if mode == "unauthorized":
                return httpx.Response(401, json={"detail": "Invalid service credentials"}, request=request)
            if mode == "malformed_body":
                return httpx.Response(200, json={"reply": "hi"}, request=request)
            if mode == "malformed_sources":
                return httpx.Response(
                    200,
                    json={"reply": "Try linen.", "model": "openai/gpt-oss-120b", "sources": ["bad"]},
                    request=request,
                )
            return httpx.Response(
                200,
                json={
                    "reply": "Pair your Linen Shirt with breathable chinos.",
                    "model": "openai/gpt-oss-120b",
                    "sources": [
                        {"title": "Linen Care", "source": "linen.md", "chunk_index": 0, "score": 0.91}
                    ],
                },
                request=request,
            )

        return lambda *args, **kwargs: httpx.Client(transport=httpx.MockTransport(_handler))

    try:
        with (
            patch.object(settings, "jwt_secret_key", _TEST_JWT_SECRET),
            patch.object(settings, "ai_service_url", "http://127.0.0.1:8002"),
            patch.object(settings, "ai_service_secret", "shared-secret-value"),
            client,
        ):
            alice_headers = _register_and_login(client, "Alice AI", "alice.ai@example.com", "StrongPass!123")
            bob_headers = _register_and_login(client, "Bob AI", "bob.ai@example.com", "StrongPass!123")

            conv = client.post(
                "/api/v1/assistant/conversations",
                headers=alice_headers,
                json={"title": "Office Capsule"},
            )
            assert conv.status_code == 201
            conv_id = conv.json()["id"]

            # Missing secret -> explicit 503, zero fabricated assistant reply
            with patch.object(settings, "ai_service_secret", ""):
                unconf = client.post(
                    f"/api/v1/assistant/conversations/{conv_id}/messages",
                    headers=alice_headers,
                    json={"message": "What should I wear today?"},
                )
                assert unconf.status_code == 503
                assert "shared-secret" not in unconf.text

            # Timeout -> 504, zero assistant message created
            with patch("app.services.ai_client_service._build_http_client", _make_mock_client("timeout")):
                timeout_res = client.post(
                    f"/api/v1/assistant/conversations/{conv_id}/messages",
                    headers=alice_headers,
                    json={"message": "What fits humid summer workwear?"},
                )
                assert timeout_res.status_code == 504

            # Check DB has 2 user messages (no assistant messages yet)
            db = session_factory()
            try:
                msgs_before_retry = db.query(Message).filter(Message.conversation_id == conv_id).all()
                assert [m.role for m in msgs_before_retry] == ["user", "user"]
            finally:
                db.close()

            # Upstream 401/malformed/connect error -> 502; retry of exact same message does not duplicate user row
            for err_mode in ("unauthorized", "connect_error", "malformed_body", "malformed_sources"):
                with patch("app.services.ai_client_service._build_http_client", _make_mock_client(err_mode)):
                    err_res = client.post(
                        f"/api/v1/assistant/conversations/{conv_id}/messages",
                        headers=alice_headers,
                        json={"message": "What fits humid summer workwear?"},
                    )
                    assert err_res.status_code == 502

            db = session_factory()
            try:
                msgs_after_retries = db.query(Message).filter(Message.conversation_id == conv_id).all()
                assert len(msgs_after_retries) == 2
            finally:
                db.close()

            # Successful retry -> reuses unanswered user row, forwards X-AI-Service-Secret, persists assistant turn
            captured_requests.clear()
            with patch("app.services.ai_client_service._build_http_client", _make_mock_client("ok")):
                ok_res = client.post(
                    f"/api/v1/assistant/conversations/{conv_id}/messages",
                    headers=alice_headers,
                    json={"message": "What fits humid summer workwear?"},
                )
                assert ok_res.status_code == 200
                body = ok_res.json()
                assert body["response_source"] == "ai_service"
                assert body["model"] == "openai/gpt-oss-120b"
                assert body["sources"][0]["source"] == "linen.md"
                assert body["assistant_message"]["content"] == "Pair your Linen Shirt with breathable chinos."

            assert len(captured_requests) == 1
            req_url, req_headers, req_json = captured_requests[0]
            assert req_url == "http://127.0.0.1:8002/assistant/chat"
            assert req_headers["x-ai-service-secret"] == "shared-secret-value"
            assert req_json["message"] == "What fits humid summer workwear?"
            assert "password_hash" not in str(req_json["user_context"])
            assert "alice.ai@example.com" not in str(req_json["user_context"])

            # Cross-user conversation rejected (404)
            assert client.get(f"/api/v1/assistant/conversations/{conv_id}", headers=bob_headers).status_code == 404
    finally:
        engine.dispose()


def test_vision_authorization_and_all_eight_features_e2e(tmp_path: Path) -> None:
    """Verify image ownership, private:// blocking, vision analyze, and all 8 API features."""
    client, _sf, engine, ids = _setup_app(tmp_path)

    def _vision_or_chat_transport(*_args, **_kwargs):
        def _handler(request: httpx.Request) -> httpx.Response:
            if str(request.url).endswith("/vision/analyze"):
                return httpx.Response(
                    200,
                    json={
                        "description": "Ivory breathable linen shirt.",
                        "items": [
                            {
                                "category": "top",
                                "visible_color": "ivory",
                                "pattern": "solid",
                                "visible_details": "collared button-down",
                            }
                        ],
                        "uncertainties": ["Exact linen weight is not visible."],
                        "model": "qwen/qwen3.8-27b",
                    },
                    request=request,
                )
            if str(request.url).endswith("/recommendations/outfits"):
                payload_in = __import__("json").loads(request.content.decode("utf-8"))
                picked = [entry["item_id"] for entry in payload_in["wardrobe_items"][:2]]
                return httpx.Response(
                    200,
                    json={
                        "outfits": [
                            {
                                "item_ids": picked,
                                "rationale": "Ivory shirt pairs cleanly with navy chinos for work.",
                                "compatibility_score": 0.91,
                                "caveats": ["Fabric breathability depends on unverified weave."],
                            }
                        ],
                        "model": "openai/gpt-oss-120b",
                        "sources": [{"title": "Color Harmony", "source": "color_combinations.json"}],
                    },
                    request=request,
                )
            return httpx.Response(
                200,
                json={"reply": "Wear your Ivory Linen Shirt with chinos.", "model": "openai/gpt-oss-120b", "sources": []},
                request=request,
            )

        return httpx.Client(transport=httpx.MockTransport(_handler))

    try:
        with (
            patch.object(settings, "jwt_secret_key", _TEST_JWT_SECRET),
            patch.object(settings, "ai_service_url", "http://127.0.0.1:8002"),
            patch.object(settings, "ai_service_secret", "shared-secret-value"),
            patch("app.services.ai_client_service._build_http_client", _vision_or_chat_transport),
            client,
        ):
            alice_h = _register_and_login(client, "Alice E2E", "alice.e2e@example.com", "StrongPass!123")
            bob_h = _register_and_login(client, "Bob E2E", "bob.e2e@example.com", "StrongPass!123")

            # 1. Profile & Style DNA & Body Analysis consent
            assert client.get("/api/v1/auth/me", headers=alice_h).status_code == 200
            dna = client.put(
                "/api/v1/style-dna",
                headers=alice_h,
                json={"user_type": "minimalist", "preferred_colors": ["ivory", "navy"]},
            )
            assert dna.status_code == 200
            aes_put = client.put(
                "/api/v1/style-dna/aesthetics",
                headers=alice_h,
                json={"aesthetic_ids": [ids["aesthetic_id"]]},
            )
            assert aes_put.status_code == 200
            body_rec = client.post(
                "/api/v1/body-analyses",
                headers=alice_h,
                json={
                    "image_url": "https://res.cloudinary.com/demo/image/upload/alice-unconfirmed.jpg",
                    "analysis_description": "Balanced silhouette",
                    "user_confirmed": False,
                    "consent_at": "2026-12-07T10:00:00Z",
                },
            )
            assert body_rec.status_code == 201

            # 2. Preferences
            pref = client.put(
                "/api/v1/preferences",
                headers=alice_h,
                json={"preferred_fabrics": ["linen"], "budget_min": 100000, "budget_max": 350000, "currency": "INR"},
            )
            assert pref.status_code == 200
            assert client.put(
                "/api/v1/preferences/brands",
                headers=alice_h,
                json={"brand_ids": [ids["brand_id"]]},
            ).status_code == 200

            # 3. Digital Closet + Vision safety checks
            top = client.post(
                "/api/v1/closet",
                headers=alice_h,
                json={
                    "name": "Ivory Linen Shirt",
                    "category": "top",
                    "color": "ivory",
                    "fabric": "linen",
                    "image_url": "https://res.cloudinary.com/demo/image/upload/alice-shirt.jpg",
                },
            )
            assert top.status_code == 201
            top_id = top.json()["id"]

            bottom = client.post(
                "/api/v1/closet",
                headers=alice_h,
                json={"name": "Navy Chinos", "category": "bottom", "color": "navy", "fabric": "cotton"},
            )
            assert bottom.status_code == 201

            private_item = client.post(
                "/api/v1/closet",
                headers=alice_h,
                json={
                    "name": "Private Jacket",
                    "category": "outerwear",
                    "image_url": "private://uploads/alice-jacket.jpg",
                },
            )
            assert private_item.status_code == 201

            # private:// cannot be forwarded externally
            assert (
                client.post(
                    f"/api/v1/closet/{private_item.json()['id']}/analyze",
                    headers=alice_h,
                    json={"prompt": "Describe"},
                ).status_code
                == 422
            )
            # Bob cannot analyze Alice's item or reuse Alice's private Cloudinary URL
            assert (
                client.post(
                    f"/api/v1/closet/{top_id}/analyze",
                    headers=bob_h,
                    json={"prompt": "Describe"},
                ).status_code
                == 404
            )
            assert (
                client.post(
                    "/api/v1/assistant/chat",
                    headers=bob_h,
                    json={
                        "message": "Describe this",
                        "image_url": "https://res.cloudinary.com/demo/image/upload/alice-shirt.jpg",
                    },
                ).status_code
                == 404
            )
            # Alice's unconfirmed body analysis image is rejected for assistant vision
            assert (
                client.post(
                    "/api/v1/assistant/chat",
                    headers=alice_h,
                    json={
                        "message": "Analyze my body image",
                        "image_url": "https://res.cloudinary.com/demo/image/upload/alice-unconfirmed.jpg",
                    },
                ).status_code
                == 422
            )

            # Valid vision analysis on Alice's item persists ai_description & returns structured fields
            vis_ok = client.post(
                f"/api/v1/closet/{top_id}/analyze",
                headers=alice_h,
                json={"save_description": True},
            )
            assert vis_ok.status_code == 200
            vis_data = vis_ok.json()
            assert vis_data["saved_to_item"] is True
            assert vis_data["items"][0]["category"] == "top"
            assert vis_data["uncertainties"] == ["Exact linen weight is not visible."]
            assert client.get(f"/api/v1/closet/{top_id}", headers=alice_h).json()["ai_description"] == "Ivory breathable linen shirt."

            # Valid assistant turn with bounded data URL image
            chat_img = client.post(
                "/api/v1/assistant/chat",
                headers=alice_h,
                json={"message": "Style this garment", "image_url": _png_data_url()},
            )
            assert chat_img.status_code == 200

            # 4. Outfit Recommendations (AI-backed) + Feedback
            gen = client.post(
                "/api/v1/recommendations/generate",
                headers=alice_h,
                json={"occasion": "work", "count": 1},
            )
            assert gen.status_code == 200
            gen_body = gen.json()
            assert gen_body["generation_mode"] == "ai"
            assert gen_body["model"] == "openai/gpt-oss-120b"
            assert gen_body["items"][0]["compatibility_score"] == 0.91
            assert gen_body["items"][0]["caveats"] == ["Fabric breathability depends on unverified weave."]
            outfit_id = gen_body["items"][0]["id"]
            assert (
                client.post(
                    f"/api/v1/recommendations/{outfit_id}/feedback",
                    headers=alice_h,
                    json={"rating": 5, "feedback_type": "save"},
                ).status_code
                == 200
            )

            # 5. Shopping (excludes demo catalog in real query by default) & Wishlist
            prods = client.get("/api/v1/products", headers=alice_h)
            assert prods.status_code == 200
            assert [p["id"] for p in prods.json()["items"]] == [ids["real_product_id"]]

            wish = client.post(
                "/api/v1/shopping",
                headers=alice_h,
                json={"product_id": ids["real_product_id"], "notes": "For winter", "status": "pending"},
            )
            assert wish.status_code == 201

            # 6. Outfit Calendar
            cal = client.post(
                "/api/v1/calendar",
                headers=alice_h,
                json={"outfit_id": outfit_id, "title": "Review Meeting", "event_date": "2026-12-20"},
            )
            assert cal.status_code == 201
            assert (
                client.post(
                    "/api/v1/calendar",
                    headers=bob_h,
                    json={"outfit_id": outfit_id, "title": "Hijack", "event_date": "2026-12-20"},
                ).status_code
                == 404
            )
    finally:
        engine.dispose()


def test_ai_recommendations_security_validation_fallback_and_retry(tmp_path: Path) -> None:
    """Verify AI outfit item ID validation, cross-user/deleted rejection, retry dedup, and fallback."""
    client, _sf, engine, _ = _setup_app(tmp_path)

    try:
        with patch.object(settings, "jwt_secret_key", _TEST_JWT_SECRET), client:
            alice_h = _register_and_login(client, "Alice Rec", "alice.rec@example.com", "StrongPass!123")
            bob_h = _register_and_login(client, "Bob Rec", "bob.rec@example.com", "StrongPass!123")

            # Empty wardrobe never calls AI service
            empty_res = client.post("/api/v1/recommendations/generate", headers=alice_h, json={"count": 2})
            assert empty_res.status_code == 200
            assert empty_res.json()["generation_mode"] == "none"
            assert empty_res.json()["items"] == []

            alice_top = client.post(
                "/api/v1/closet",
                headers=alice_h,
                json={"name": "White Tee", "category": "top", "color": "white"},
            ).json()["id"]
            alice_bottom = client.post(
                "/api/v1/closet",
                headers=alice_h,
                json={"name": "Navy Jeans", "category": "bottom", "color": "navy"},
            ).json()["id"]
            alice_deleted = client.post(
                "/api/v1/closet",
                headers=alice_h,
                json={"name": "Old Jacket", "category": "outerwear", "color": "black"},
            ).json()["id"]
            client.delete(f"/api/v1/closet/{alice_deleted}", headers=alice_h)
            bob_item = client.post(
                "/api/v1/closet",
                headers=bob_h,
                json={"name": "Bob Sweater", "category": "top", "color": "green"},
            ).json()["id"]

            def _mock_transport(mode: str):
                def _handler(request: httpx.Request) -> httpx.Response:
                    if mode == "timeout":
                        raise httpx.ReadTimeout("timeout", request=request)
                    if mode == "cross_user":
                        return httpx.Response(
                            200,
                            json={
                                "outfits": [
                                    {
                                        "item_ids": [alice_top, bob_item],
                                        "rationale": "Hijack attempt",
                                        "compatibility_score": 0.8,
                                        "caveats": [],
                                    }
                                ],
                                "model": "openai/gpt-oss-120b",
                                "sources": [],
                            },
                            request=request,
                        )
                    if mode == "deleted_item":
                        return httpx.Response(
                            200,
                            json={
                                "outfits": [
                                    {
                                        "item_ids": [alice_top, alice_deleted],
                                        "rationale": "Inactive item",
                                        "compatibility_score": 0.7,
                                        "caveats": [],
                                    }
                                ],
                                "model": "openai/gpt-oss-120b",
                                "sources": [],
                            },
                            request=request,
                        )
                    if mode == "malformed_score":
                        return httpx.Response(
                            200,
                            json={
                                "outfits": [
                                    {
                                        "item_ids": [alice_top, alice_bottom],
                                        "rationale": "Bad score",
                                        "compatibility_score": 1.8,
                                        "caveats": [],
                                    }
                                ],
                                "model": "openai/gpt-oss-120b",
                                "sources": [],
                            },
                            request=request,
                        )
                    return httpx.Response(
                        200,
                        json={
                            "outfits": [
                                {
                                    "item_ids": [alice_top, alice_bottom],
                                    "rationale": "Classic white and navy combination.",
                                    "compatibility_score": 0.88,
                                    "caveats": ["Weather suitability unverified."],
                                }
                            ],
                            "model": "openai/gpt-oss-120b",
                            "sources": [],
                        },
                        request=request,
                    )

                return lambda *_a, **_kw: httpx.Client(transport=httpx.MockTransport(_handler))

            with (
                patch.object(settings, "ai_service_url", "http://127.0.0.1:8002"),
                patch.object(settings, "ai_service_secret", "shared-secret"),
            ):
                # Reject cross-user item IDs strictly when fallback disabled
                with patch("app.services.ai_client_service._build_http_client", _mock_transport("cross_user")):
                    bad_cross = client.post(
                        "/api/v1/recommendations/generate",
                        headers=alice_h,
                        json={"occasion": "casual", "count": 1, "allow_fallback": False},
                    )
                    assert bad_cross.status_code == 502

                # Reject inactive item IDs strictly when fallback disabled
                with patch("app.services.ai_client_service._build_http_client", _mock_transport("deleted_item")):
                    assert (
                        client.post(
                            "/api/v1/recommendations/generate",
                            headers=alice_h,
                            json={"occasion": "casual", "count": 1, "allow_fallback": False},
                        ).status_code
                        == 502
                    )

                # Reject malformed score strictly
                with patch("app.services.ai_client_service._build_http_client", _mock_transport("malformed_score")):
                    assert (
                        client.post(
                            "/api/v1/recommendations/generate",
                            headers=alice_h,
                            json={"occasion": "casual", "count": 1, "allow_fallback": False},
                        ).status_code
                        == 502
                    )

                # Timeout returns 504 when allow_fallback=False
                with patch("app.services.ai_client_service._build_http_client", _mock_transport("timeout")):
                    assert (
                        client.post(
                            "/api/v1/recommendations/generate",
                            headers=alice_h,
                            json={"occasion": "casual", "count": 1, "allow_fallback": False},
                        ).status_code
                        == 504
                    )

                # Valid AI suggestion + retry deduplication
                with patch("app.services.ai_client_service._build_http_client", _mock_transport("ok")):
                    first = client.post(
                        "/api/v1/recommendations/generate",
                        headers=alice_h,
                        json={"occasion": "casual", "count": 1},
                    )
                    assert first.status_code == 200
                    assert first.json()["generation_mode"] == "ai"
                    assert len(first.json()["items"]) == 1

                    retry = client.post(
                        "/api/v1/recommendations/generate",
                        headers=alice_h,
                        json={"occasion": "casual", "count": 1},
                    )
                    assert retry.status_code == 200
                    assert retry.json()["generation_mode"] == "ai"
                    assert len(retry.json()["items"]) == 0

                # New outfit added so rule-based fallback can produce non-duplicate on timeout
                client.post(
                    "/api/v1/closet",
                    headers=alice_h,
                    json={"name": "Olive Shirt", "category": "top", "color": "olive"},
                )
                with patch("app.services.ai_client_service._build_http_client", _mock_transport("timeout")):
                    fb = client.post(
                        "/api/v1/recommendations/generate",
                        headers=alice_h,
                        json={"occasion": "casual", "count": 1, "allow_fallback": True},
                    )
                    assert fb.status_code == 200
                    fb_body = fb.json()
                    assert fb_body["generation_mode"] == "rule_based_fallback"
                    assert "fallback" in fb_body["message"].lower()
                    assert len(fb_body["items"]) == 1
    finally:
        engine.dispose()


def test_structured_vision_validation_and_malformed_responses(tmp_path: Path) -> None:
    """Verify structured clothing items/uncertainties and rejection of malformed payloads."""
    client, _sf, engine, _ = _setup_app(tmp_path)

    def _make_vision(payload: dict, status_code: int = 200):
        def _handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(status_code, json=payload, request=request)

        return lambda *_a, **_kw: httpx.Client(transport=httpx.MockTransport(_handler))

    try:
        with (
            patch.object(settings, "jwt_secret_key", _TEST_JWT_SECRET),
            patch.object(settings, "ai_service_url", "http://127.0.0.1:8002"),
            patch.object(settings, "ai_service_secret", "shared-secret"),
            client,
        ):
            alice_h = _register_and_login(client, "Alice Vis", "alice.vis@example.com", "StrongPass!123")
            item_id = client.post(
                "/api/v1/closet",
                headers=alice_h,
                json={
                    "name": "Olive Hoodie",
                    "category": "top",
                    "image_url": "https://res.cloudinary.com/demo/image/upload/hoodie.png",
                },
            ).json()["id"]

            # Malformed items field triggers 502
            with patch(
                "app.services.ai_client_service._build_http_client",
                _make_vision({"description": "Hoodie", "items": "invalid", "model": "qwen/qwen3.8-27b"}),
            ):
                assert client.post(f"/api/v1/closet/{item_id}/analyze", headers=alice_h, json={}).status_code == 502

            # Structured valid output preserves items and uncertainties cleanly
            with patch(
                "app.services.ai_client_service._build_http_client",
                _make_vision(
                    {
                        "description": "Olive hooded sweatshirt.",
                        "items": [
                            {
                                "category": "hoodie",
                                "visible_color": "olive",
                                "pattern": "solid",
                                "visible_details": "drawstring hood",
                            }
                        ],
                        "uncertainties": ["Back construction not visible."],
                        "model": "qwen/qwen3.8-27b",
                    }
                ),
            ):
                ok = client.post(f"/api/v1/closet/{item_id}/analyze", headers=alice_h, json={})
                assert ok.status_code == 200
                data = ok.json()
                assert data["description"] == "Olive hooded sweatshirt."
                assert data["items"] == [
                    {
                        "category": "hoodie",
                        "visible_color": "olive",
                        "pattern": "solid",
                        "visible_details": "drawstring hood",
                    }
                ]
                assert data["uncertainties"] == ["Back construction not visible."]
    finally:
        engine.dispose()
