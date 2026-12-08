"""Targeted tests for Phase 19.1 Multi-Store AI Shopping Discovery & merchant providers."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from urllib.parse import urlparse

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
from app.modules.shopping.merchant_providers import (
    APPROVED_MERCHANT_DOMAINS,
    build_merchant_links_for_keywords,
    build_merchant_search_link,
    sanitize_search_keywords,
    validate_approved_merchant_url,
)
from app.modules.shopping.shopping_service import discover_shopping_for_user
from app.modules.shopping.shopping_validation import ShoppingDiscoveryRequest
from app.modules.style_dna.models import Aesthetic
from app.modules.style_dna.repository import replace_user_aesthetics, upsert_style_dna
from app.services.ai_client_service import (
    AIProviderInvocationError,
    AIProviderTimeoutError,
    AIShoppingDiscoveryResult,
    ShoppingDiscoveryConceptResult,
)
from app.services.database_service import transaction_scope
from app.utils.api_error import APIError


def _setup_discovery_env(
    tmp_path: Path,
) -> tuple[TestClient, object, sessionmaker[Session], Engine, int, int]:
    temp_db = tmp_path / "shopping_discovery.db"
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{temp_db.as_posix()}")
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{temp_db.as_posix()}", enable_wal=False)
    session_factory = create_session_factory(engine)
    db = session_factory()
    try:
        with transaction_scope(db):
            user_a = create_user(
                db,
                name="Alice Discovery",
                email="alice.secret@stylesense.test",
                password_hash="not-used",
                is_active=True,
            )
            user_b = create_user(
                db,
                name="Bob Minimal",
                email="bob.minimal@stylesense.test",
                password_hash="not-used",
                is_active=True,
            )
            aes = Aesthetic(name="Minimalist", description="Clean basics")
            db.add(aes)
            db.flush()

            brand = Brand(name="Fabindia", website="https://www.fabindia.com")
            db.add(brand)
            db.flush()

            upsert_style_dna(
                db,
                user_a.id,
                user_type="Creative",
                preferred_colors=["Olive", "Beige"],
                style_description="Breathable linen textures.",
            )
            replace_user_aesthetics(db, user_a.id, [aes.id])
            replace_user_brands(db, user_a.id, [brand.id])
            upsert_preferences(
                db,
                user_a.id,
                preferred_fabrics=["linen", "cotton"],
                preferred_fit="relaxed",
                budget_min=150000,
                budget_max=400000,
                currency="INR",
            )
            create_clothing_item(
                db,
                user_a.id,
                name="Olive Linen Overshirt",
                category="top",
                color="Olive",
                fabric="linen",
                image_url="https://res.cloudinary.com/demo/image/upload/private_alice_closet.jpg",
            )
            user_a_id = user_a.id
            user_b_id = user_b.id
    finally:
        db.close()

    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        sess = session_factory()
        try:
            yield sess
        finally:
            sess.close()

    app.dependency_overrides[get_db] = override_get_db
    return TestClient(app), app, session_factory, engine, user_a_id, user_b_id


class _FakeDiscoveryAIClient:
    def __init__(self, *, response=None, error=None, configured=True) -> None:
        self._response = response
        self._error = error
        self._configured = configured

    def is_configured(self) -> bool:
        return self._configured

    def discover_shopping(self, **kwargs):
        if self._error is not None:
            raise self._error
        return self._response


def test_merchant_url_encoding_and_budget_support() -> None:
    links = build_merchant_links_for_keywords(
        "beige relaxed linen shirt",
        platform="all",
        budget_min_minor=150000,
        budget_max_minor=350000,
        currency="INR",
    )
    by_id = {link.merchant_id: link for link in links}
    assert set(by_id) == {"amazon_india", "myntra", "ajio"}

    amazon = by_id["amazon_india"]
    assert amazon.approved_domain == "www.amazon.in"
    assert "k=beige+relaxed+linen+shirt" in amazon.url
    assert "low-price=1500" in amazon.url
    assert "high-price=3500" in amazon.url
    assert amazon.budget_applied is True

    myntra = by_id["myntra"]
    assert myntra.url == "https://www.myntra.com/beige-relaxed-linen-shirt?rawQuery=beige%20relaxed%20linen%20shirt"
    assert myntra.budget_applied is False
    assert myntra.filter_instruction and "Myntra" in myntra.filter_instruction

    ajio = by_id["ajio"]
    assert ajio.url == "https://www.ajio.com/search/?text=beige%20relaxed%20linen%20shirt"
    assert ajio.budget_applied is False
    assert ajio.filter_instruction and "AJIO" in ajio.filter_instruction

    for link in links:
        parsed = urlparse(link.url)
        assert parsed.scheme == "https"
        assert parsed.hostname in APPROVED_MERCHANT_DOMAINS


def test_merchant_url_security_rejects_unsafe_schemes_domains_and_redirects() -> None:
    assert sanitize_search_keywords("linen shirt https://evil.com/phish") == "linen shirt"

    with pytest.raises(ValueError):
        build_merchant_search_link("amazon_india", "https://evil.com")

    for bad_url in (
        "http://www.amazon.in/s?k=shirt",
        "javascript:alert(1)",
        "intent://www.myntra.com/shirts#Intent;end",
        "https://evil.example.com/s?k=shirt",
        "https://www.myntra.com/shirts?rawQuery=test",  # wrong domain for amazon_india
        "https://user:pass@www.amazon.in/s?k=shirt",
        "https://www.amazon.in/s?k=shirt&redirect=https://evil.com",
        "https://www.ajio.com/search/?text=shirt#frag",
    ):
        with pytest.raises(ValueError):
            validate_approved_merchant_url("amazon_india", bad_url)


def test_discovery_request_validation_and_empty_user_profile(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        ShoppingDiscoveryRequest(budget_min=500000, budget_max=100000)

    with pytest.raises(ValueError):
        ShoppingDiscoveryRequest(max_suggestions=3)

    _, _, session_factory, engine, _, empty_user_id = _setup_discovery_env(tmp_path)
    try:
        db = session_factory()
        try:
            res = discover_shopping_for_user(
                db,
                empty_user_id,
                ShoppingDiscoveryRequest(use_ai=False, max_suggestions=4),
            )
            assert res.generation_mode == "rule_based"
            assert len(res.suggestions) == 4
            for card in res.suggestions:
                assert card.suggestion_label == "Rule-Based Style Suggestion"
                assert card.suggested_budget_min is None
                assert card.suggested_budget_max is None
                assert len(card.merchant_links) == 3
        finally:
            db.close()
    finally:
        engine.dispose()


def test_discovery_ai_success_and_deterministic_fallback_and_strict_errors(tmp_path: Path) -> None:
    _, _, session_factory, engine, user_a_id, _ = _setup_discovery_env(tmp_path)
    try:
        db = session_factory()
        try:
            fake_ai = _FakeDiscoveryAIClient(
                response=AIShoppingDiscoveryResult(
                    suggestions=[
                        ShoppingDiscoveryConceptResult(
                            title="Navy Relaxed Cotton Chinos",
                            category="bottom",
                            recommended_colors=["Navy"],
                            aesthetics=["Minimalist"],
                            occasions=["Work", "Casual"],
                            styling_explanation="Balances your olive linen overshirt with clean structured bottoms.",
                            wardrobe_gap_explanation="Fills missing bottomwear in your closet.",
                            suggested_budget_min=150000,
                            suggested_budget_max=350000,
                            suggested_currency="INR",
                            search_keywords="navy relaxed cotton chinos",
                        ),
                        ShoppingDiscoveryConceptResult(
                            title="Sand Suede Minimalist Sneakers",
                            category="footwear",
                            recommended_colors=["Beige"],
                            aesthetics=["Minimalist"],
                            occasions=["Everyday"],
                            styling_explanation="Complements warm neutrals and linen textures.",
                            wardrobe_gap_explanation="Adds everyday footwear rotation.",
                            suggested_budget_min=200000,
                            suggested_budget_max=400000,
                            suggested_currency="INR",
                            search_keywords="beige casual suede sneakers",
                        ),
                        ShoppingDiscoveryConceptResult(
                            title="Ecru Structured Cotton Blazer",
                            category="outerwear",
                            recommended_colors=["Beige"],
                            aesthetics=["Smart Casual"],
                            occasions=["Office"],
                            styling_explanation="Sharp warm-weather layering piece.",
                            wardrobe_gap_explanation="Adds outerwear structure.",
                            suggested_budget_min=250000,
                            suggested_budget_max=400000,
                            suggested_currency="INR",
                            search_keywords="beige cotton casual blazer",
                        ),
                        ShoppingDiscoveryConceptResult(
                            title="Tan Woven Leather Belt",
                            category="accessory",
                            recommended_colors=["Brown"],
                            aesthetics=["Classic"],
                            occasions=["Work"],
                            styling_explanation="Ties together chinos and loafers cleanly.",
                            wardrobe_gap_explanation=None,
                            suggested_budget_min=100000,
                            suggested_budget_max=200000,
                            suggested_currency="INR",
                            search_keywords="tan leather casual belt",
                        ),
                    ],
                    model="openai/gpt-oss-120b",
                    sources=[],
                )
            )
            ai_res = discover_shopping_for_user(
                db,
                user_a_id,
                ShoppingDiscoveryRequest(platform="amazon_india", max_suggestions=4, use_ai=True),
                ai_client=fake_ai,  # type: ignore[arg-type]
            )
            assert ai_res.generation_mode == "ai"
            assert ai_res.model == "openai/gpt-oss-120b"
            assert len(ai_res.suggestions) == 4
            assert all(c.suggestion_label == "AI Style Suggestion" for c in ai_res.suggestions)
            assert all(len(c.merchant_links) == 1 and c.merchant_links[0].merchant_id == "amazon_india" for c in ai_res.suggestions)

            # Fallback on AI provider error
            failing_client = _FakeDiscoveryAIClient(error=AIProviderInvocationError("Upstream 502"))
            fallback = discover_shopping_for_user(
                db,
                user_a_id,
                ShoppingDiscoveryRequest(max_suggestions=5, use_ai=True, allow_fallback=True),
                ai_client=failing_client,  # type: ignore[arg-type]
            )
            assert fallback.generation_mode == "rule_based_fallback"
            assert fallback.fallback_reason == "Upstream 502"
            assert len(fallback.suggestions) == 5
            assert all(c.suggestion_label == "Rule-Based Style Suggestion" for c in fallback.suggestions)

            # Strict mode raises APIError(504) on timeout
            timeout_client = _FakeDiscoveryAIClient(error=AIProviderTimeoutError("Timed out"))
            with pytest.raises(APIError) as exc_info:
                discover_shopping_for_user(
                    db,
                    user_a_id,
                    ShoppingDiscoveryRequest(use_ai=True, allow_fallback=False),
                    ai_client=timeout_client,  # type: ignore[arg-type]
                )
            assert exc_info.value.status_code == 504
        finally:
            db.close()
    finally:
        engine.dispose()


def test_discovery_endpoint_auth_and_context_isolation(tmp_path: Path) -> None:
    client, app, session_factory, engine, user_a_id, user_b_id = _setup_discovery_env(tmp_path)
    try:
        unauth = client.post("/api/v1/shopping/discover", json={})
        assert unauth.status_code == 401

        def override_as_b() -> User:
            s = session_factory()
            try:
                user = s.get(User, user_b_id)
                assert user is not None
                return user
            finally:
                s.close()

        app.dependency_overrides[get_current_user] = override_as_b

        resp_b = client.post(
            "/api/v1/shopping/discover",
            json={"use_ai": False, "max_suggestions": 4},
        )
        assert resp_b.status_code == 200
        body_b = resp_b.json()
        serialized = str(body_b)
        assert "alice.secret@stylesense.test" not in serialized
        assert "private_alice_closet" not in serialized
        assert body_b["generation_mode"] == "rule_based"
        # User B has no tops yet either -> wardrobe_gaps includes top; no user A budget leakage
        assert all(card["suggested_budget_min"] is None for card in body_b["suggestions"])
        assert all(
            link["approved_domain"] in APPROVED_MERCHANT_DOMAINS
            for card in body_b["suggestions"]
            for link in card["merchant_links"]
        )

        # User A explicitly requests discovery with personal profile
        def override_as_a() -> User:
            s = session_factory()
            try:
                user = s.get(User, user_a_id)
                assert user is not None
                return user
            finally:
                s.close()

        app.dependency_overrides[get_current_user] = override_as_a
        resp_a = client.post(
            "/api/v1/shopping/discover",
            json={"use_ai": False, "max_suggestions": 4, "category": "bottom"},
        )
        assert resp_a.status_code == 200
        body_a = resp_a.json()
        assert body_a["suggestions"][0]["category"] == "bottom"
        assert body_a["suggestions"][0]["suggested_budget_min"] == 150000
        assert body_a["suggestions"][0]["suggested_budget_max"] == 400000
        assert "alice.secret@stylesense.test" not in str(body_a)
        assert "private_alice_closet" not in str(body_a)
    finally:
        engine.dispose()
