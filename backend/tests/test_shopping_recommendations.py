"""Targeted tests for personalized shopping recommendations and catalog filters."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timezone
from pathlib import Path

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import BACKEND_DIR
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_current_user, get_db
from app.main import create_app
from app.modules.auth.models import User
from app.modules.auth.repository import create_user
from app.modules.closet.repository import create_clothing_item
from app.modules.preferences.models import Brand
from app.modules.preferences.repository import replace_user_brands, upsert_preferences
from app.modules.shopping.repository import upsert_product
from app.modules.shopping.shopping_service import recommend_shopping_for_user
from app.modules.shopping.shopping_validation import ShoppingRecommendationRequest
from app.modules.style_dna.models import Aesthetic
from app.modules.style_dna.repository import replace_user_aesthetics, upsert_style_dna
from app.services.ai_client_service import (
    AIProviderInvocationError,
    AIProviderTimeoutError,
    AIShoppingRecommendationsResult,
    ShoppingSuggestionResult,
)
from app.services.database_service import transaction_scope
from app.utils.api_error import APIError


def _seed_curated_fixture(db: Session) -> tuple[int, list[int]]:
    with transaction_scope(db):
        user = create_user(
            db,
            name="Shopping Tester",
            email="shop.tester@stylesense.test",
            password_hash="not-used-in-test",
            is_active=True,
        )
        aes_min = Aesthetic(name="Minimalist", description="Minimalist clean cuts")
        aes_street = Aesthetic(name="Streetwear", description="Urban relaxed layers")
        db.add_all([aes_min, aes_street])
        db.flush()

        b_levis = Brand(name="Levi's", website="https://www.levi.in")
        b_snitch = Brand(name="Snitch", website="https://www.snitch.co.in")
        db.add_all([b_levis, b_snitch])
        db.flush()

        upsert_style_dna(
            db,
            user.id,
            user_type="Everyday Minimalist",
            preferred_colors=["Navy", "White"],
            style_description="Breathable cotton essentials.",
        )
        replace_user_aesthetics(db, user.id, [aes_min.id])
        replace_user_brands(db, user.id, [b_levis.id])
        upsert_preferences(
            db,
            user.id,
            preferred_fabrics=["cotton"],
            preferred_fit="regular",
            budget_min=100000,
            budget_max=350000,
            currency="INR",
        )
        # Wardrobe has only tops -> footwear/bottoms are gaps
        create_clothing_item(
            db,
            user.id,
            name="White Oxford Shirt",
            category="top",
            color="White",
            fabric="cotton",
        )

        now = datetime.now(timezone.utc)
        p_match = upsert_product(
            db,
            name="Men's 511 Navy Slim Fit Mid Rise Chinos",
            brand_id=b_levis.id,
            category="bottom",
            color="Navy",
            aesthetic_tags=["Minimalist", "Smart Casual"],
            description="Cotton blend slim fit chinos in navy.",
            price=299900,
            currency="INR",
            product_url="https://www.levi.in/products/mens-511-navy-chinos-test",
            image_url="https://cdn.shopify.com/example1.jpg",
            source="curated_catalog",
            last_verified_at=now,
        )
        p_other = upsert_product(
            db,
            name="Neon Streetwear Oversized Jacket",
            brand_id=b_snitch.id,
            category="outerwear",
            color="Orange",
            aesthetic_tags=["Streetwear"],
            description="Heavy polyester outerwear.",
            price=699900,
            currency="INR",
            product_url="https://www.snitch.co.in/products/neon-jacket-test",
            image_url="https://cdn.shopify.com/example2.jpg",
            source="curated_catalog",
            last_verified_at=now,
        )
        p_demo = upsert_product(
            db,
            name="Demo Fake Coat",
            brand_id=b_snitch.id,
            category="outerwear",
            color="Navy",
            aesthetic_tags=["Minimalist"],
            description="Demo item",
            price=199900,
            currency="INR",
            product_url="https://example.com/demo-coat",
            image_url="https://example.com/demo-coat.jpg",
            source="demo_catalog",
        )
        p_unverified = upsert_product(
            db,
            name="Unverified Live Shirt",
            brand_id=b_snitch.id,
            category="top",
            color="Navy",
            aesthetic_tags=["Minimalist"],
            description="No verification timestamp",
            price=159900,
            currency="INR",
            product_url="https://www.snitch.co.in/products/unverified-shirt-test",
            image_url="https://cdn.shopify.com/example3.jpg",
            source="manual_import",
            last_verified_at=None,
        )
        p_inactive = upsert_product(
            db,
            name="Inactive Archived Jeans",
            brand_id=b_levis.id,
            category="bottom",
            color="Blue",
            aesthetic_tags=["Classic"],
            description="Inactive listing",
            price=259900,
            currency="INR",
            product_url="https://www.levi.in/products/inactive-jeans-test",
            image_url="https://cdn.shopify.com/example4.jpg",
            source="curated_catalog",
            last_verified_at=now,
            is_active=False,
        )
        return user.id, [p_match.id, p_other.id, p_demo.id, p_unverified.id, p_inactive.id]


def _setup_api_env(
    tmp_path: Path,
) -> tuple[TestClient, object, sessionmaker[Session], Engine, int, list[int]]:
    temp_db = tmp_path / "shopping_rec_api.db"
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    session_factory = create_session_factory(engine)
    db = session_factory()
    try:
        user_id, product_ids = _seed_curated_fixture(db)
    finally:
        db.close()

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        db_sess = session_factory()
        try:
            yield db_sess
        finally:
            db_sess.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), app, session_factory, engine, user_id, product_ids


class _FakeAIClient:
    def __init__(self, *, response=None, error=None, configured=True) -> None:
        self._response = response
        self._error = error
        self._configured = configured

    def is_configured(self) -> bool:
        return self._configured

    def recommend_shopping(self, **kwargs):
        if self._error is not None:
            raise self._error
        return self._response


def test_public_products_color_and_aesthetic_filters_and_demo_isolation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import app.api.router as api_router_module

    client, _, _, engine, _, product_ids = _setup_api_env(tmp_path)
    try:
        # Default (include_demo=False) excludes demo and inactive items even in development.
        resp_default = client.get(
            "/api/v1/products",
            params={"color": "Navy", "aesthetic": "Minimalist"},
        )
        assert resp_default.status_code == 200
        body_default = resp_default.json()
        assert body_default["count"] == 2
        by_id = {entry["id"]: entry for entry in body_default["items"]}
        assert set(by_id) == {product_ids[0], product_ids[3]}
        item = by_id[product_ids[0]]
        assert item["brand_name"] == "Levi's"
        assert item["color"] == "Navy"
        assert item["aesthetic_tags"] == ["Minimalist", "Smart Casual"]
        assert item["is_verified"] is True
        assert item["is_demonstration"] is False
        assert by_id[product_ids[3]]["is_verified"] is False

        # In production, include_demo=True is ignored and demo items stay isolated.
        monkeypatch.setattr(api_router_module.settings, "app_env", "production")
        resp_prod = client.get(
            "/api/v1/products",
            params={"color": "Navy", "aesthetic": "Minimalist", "include_demo": True},
        )
        assert resp_prod.status_code == 200
        assert {entry["id"] for entry in resp_prod.json()["items"]} == {product_ids[0], product_ids[3]}
    finally:
        engine.dispose()


def test_recommend_shopping_ai_validation_and_canonical_hydration(
    schema_engine: Engine,
    test_session_factory: sessionmaker[Session],
) -> None:
    db = test_session_factory()
    try:
        user_id, product_ids = _seed_curated_fixture(db)
        def fake_recommend_shopping(**kwargs):
            supplied_ids = {item["product_id"] for item in kwargs["candidate_products"]}
            assert supplied_ids == {product_ids[0], product_ids[1]}
            return AIShoppingRecommendationsResult(
                recommendations=[
                    ShoppingSuggestionResult(
                        product_id=product_ids[0],
                        rationale="Navy cotton chinos fill your bottomwear gap and fit your Minimalist Style DNA.",
                        match_reasons=["Fills bottom wardrobe gap", "Preferred brand Levi's"],
                        compatibility_score=0.92,
                    ),
                    # Out-of-catalog / demo / unverified / inactive IDs must all be rejected cleanly
                    ShoppingSuggestionResult(
                        product_id=product_ids[2],
                        rationale="Should not surface demo item",
                        match_reasons=[],
                        compatibility_score=0.8,
                    ),
                    ShoppingSuggestionResult(
                        product_id=product_ids[3],
                        rationale="Should not surface unverified item",
                        match_reasons=[],
                        compatibility_score=0.8,
                    ),
                    ShoppingSuggestionResult(
                        product_id=product_ids[4],
                        rationale="Should not surface inactive item",
                        match_reasons=[],
                        compatibility_score=0.8,
                    ),
                    ShoppingSuggestionResult(
                        product_id=999999,
                        rationale="Unknown ID",
                        match_reasons=[],
                        compatibility_score=0.7,
                    ),
                ],
                model="openai/gpt-oss-120b",
                sources=[{"title": "Capsule Basics", "source": "kb", "chunk_index": 0, "score": 0.9}],
            )

        fake_client = _FakeAIClient()
        fake_client.recommend_shopping = fake_recommend_shopping  # type: ignore[method-assign]
        result = recommend_shopping_for_user(
            db,
            user_id,
            ShoppingRecommendationRequest(max_recommendations=4, use_ai=True),
            ai_client=fake_client,  # type: ignore[arg-type]
        )
        assert result.generation_mode == "ai"
        assert result.model == "openai/gpt-oss-120b"
        assert len(result.recommendations) == 1
        rec = result.recommendations[0]
        assert rec.product.id == product_ids[0]
        assert rec.product.price == 299900
        assert "bottom" in result.wardrobe_gaps
    finally:
        db.close()


def test_recommend_shopping_deterministic_fallback_and_strict_errors(
    schema_engine: Engine,
    test_session_factory: sessionmaker[Session],
) -> None:
    db = test_session_factory()
    try:
        user_id, product_ids = _seed_curated_fixture(db)

        failing_client = _FakeAIClient(error=AIProviderInvocationError("Upstream 502"))
        fallback = recommend_shopping_for_user(
            db,
            user_id,
            ShoppingRecommendationRequest(max_recommendations=6, use_ai=True, allow_fallback=True),
            ai_client=failing_client,  # type: ignore[arg-type]
        )
        assert fallback.generation_mode == "rule_based_fallback"
        assert fallback.fallback_reason == "Upstream 502"
        assert [r.product.id for r in fallback.recommendations] == [product_ids[0], product_ids[1]]
        assert fallback.recommendations[0].compatibility_score > fallback.recommendations[1].compatibility_score

        timeout_client = _FakeAIClient(error=AIProviderTimeoutError("Timed out"))
        with pytest.raises(APIError) as exc_info:
            recommend_shopping_for_user(
                db,
                user_id,
                ShoppingRecommendationRequest(use_ai=True, allow_fallback=False),
                ai_client=timeout_client,  # type: ignore[arg-type]
            )
        assert exc_info.value.status_code == 504
    finally:
        db.close()


def test_shopping_recommendations_endpoint_auth_and_wishlist_metadata(tmp_path: Path) -> None:
    client, app, session_factory, engine, user_id, product_ids = _setup_api_env(tmp_path)
    try:
        unauth = client.post("/api/v1/shopping/recommendations", json={})
        assert unauth.status_code == 401

        def override_user() -> User:
            s = session_factory()
            try:
                user = s.get(User, user_id)
                assert user is not None
                return user
            finally:
                s.close()

        app.dependency_overrides[get_current_user] = override_user

        rec_resp = client.post(
            "/api/v1/shopping/recommendations",
            json={"use_ai": False, "max_recommendations": 4},
        )
        assert rec_resp.status_code == 200
        data = rec_resp.json()
        assert data["generation_mode"] == "rule_based"
        assert len(data["recommendations"]) == 2
        assert data["recommendations"][0]["product"]["id"] == product_ids[0]
        assert data["recommendations"][0]["product"]["brand_name"] == "Levi's"

        save_resp = client.post(
            "/api/v1/shopping",
            json={"product_id": product_ids[0], "notes": "Check slim 32"},
        )
        assert save_resp.status_code == 201
        saved = save_resp.json()
        assert saved["brand_name"] == "Levi's"
        assert saved["color"] == "Navy"
        assert saved["aesthetic_tags"] == ["Minimalist", "Smart Casual"]
        assert saved["last_verified_at"] is not None
    finally:
        engine.dispose()
