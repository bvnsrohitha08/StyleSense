"""Comprehensive isolated tests for Phase 19.3 intelligent shopping personalization."""

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path
from urllib.parse import urlparse

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import BACKEND_DIR, settings
from app.database import create_db_engine, create_session_factory
from app.dependencies import get_current_user, get_db
from app.main import create_app
from app.modules.auth.models import User
from app.modules.auth.repository import create_user
from app.modules.closet.repository import create_clothing_item
from app.modules.preferences.repository import upsert_preferences
from app.modules.recommendations.models import Outfit, OutfitItem
from app.modules.shopping.models import SavedShoppingConcept
from app.modules.shopping.planning_service import (
    PlannedConceptData,
    allocate_smart_budget,
    plan_shopping_for_user,
)
from app.modules.shopping.repository import add_to_wishlist, upsert_product
from app.modules.shopping.shopping_validation import ShoppingPlanRequest
from app.modules.style_dna.models import Aesthetic
from app.modules.style_dna.repository import replace_user_aesthetics, upsert_style_dna
from app.services.ai_client_service import (
    AIProviderInvocationError,
    AIProviderTimeoutError,
    AIShoppingPlanResult,
    ShoppingPlanConceptResult,
)
from app.services.database_service import transaction_scope

_TEST_JWT_SECRET = "stylesense-test-only-phase193-shopping-jwt-key-32-chars"


@pytest.fixture(autouse=True)
def _isolated_test_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """Keep tests self-contained without depending on developer local .env secrets."""
    monkeypatch.setattr(settings, "jwt_secret_key", _TEST_JWT_SECRET)


def _setup_phase193_env(
    tmp_path: Path,
) -> tuple[TestClient, sessionmaker[Session], Engine, dict[str, int]]:
    db_file = tmp_path / "shopping_phase193.db"
    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_file.as_posix()}")
    command.upgrade(cfg, "head")

    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}", enable_wal=False)
    session_factory = create_session_factory(engine)
    db = session_factory()
    try:
        with transaction_scope(db):
            alice = create_user(
                db,
                name="Alice Planner",
                email="alice.plan@stylesense.test",
                password_hash="not-used",
                is_active=True,
            )
            bob = create_user(
                db,
                name="Bob Other",
                email="bob.other@stylesense.test",
                password_hash="not-used",
                is_active=True,
            )
            aes = Aesthetic(name="Minimalist", description="Clean minimalist tailoring")
            db.add(aes)
            db.flush()

            upsert_style_dna(db, alice.id, preferred_colors=["Navy", "Olive"])
            replace_user_aesthetics(db, alice.id, [aes.id])
            upsert_preferences(
                db,
                alice.id,
                preferred_fabrics=["cotton", "linen"],
                preferred_fit="regular",
            )

            # Alice owns 2 tops + 1 bottom + 0 outerwear + 0 footwear
            shirt = create_clothing_item(
                db,
                alice.id,
                name="Navy Cotton Shirt",
                category="top",
                subcategory="shirt",
                color="Navy",
                fabric="cotton",
                image_url="private://closet/1",
                tags=["Work", "Smart Casual", "All-Season"],
            )
            white_tee = create_clothing_item(
                db,
                alice.id,
                name="White Linen Tee",
                category="top",
                subcategory="t-shirt",
                color="White",
                fabric="linen",
                tags=["Casual", "Summer"],
            )
            chinos = create_clothing_item(
                db,
                alice.id,
                name="Beige Chinos",
                category="bottom",
                subcategory="chinos",
                color="Beige",
                fabric="cotton",
                tags=["Work", "Smart Casual"],
            )
            bob_item = create_clothing_item(
                db,
                bob.id,
                name="Bob Private Blazer",
                category="outerwear",
                color="Black",
            )

            outfit = Outfit(
                user_id=alice.id,
                name="Smart Casual Work Look",
                occasion="Work",
                is_saved=True,
            )
            db.add(outfit)
            db.flush()
            db.add_all(
                [
                    OutfitItem(outfit_id=outfit.id, clothing_item_id=shirt.id, user_id=alice.id),
                    OutfitItem(outfit_id=outfit.id, clothing_item_id=chinos.id, user_id=alice.id),
                ]
            )
            db.flush()

            ids = {
                "alice_id": alice.id,
                "bob_id": bob.id,
                "shirt_id": shirt.id,
                "white_tee_id": white_tee.id,
                "chinos_id": chinos.id,
                "bob_item_id": bob_item.id,
                "outfit_id": outfit.id,
            }
    finally:
        db.close()

    current_user_id = {"value": ids["alice_id"]}
    app = create_app()

    def override_db() -> Generator[Session, None, None]:
        sess = session_factory()
        try:
            yield sess
        finally:
            sess.close()

    def override_user() -> User:
        sess = session_factory()
        try:
            u = sess.get(User, current_user_id["value"])
            assert u is not None
            return u
        finally:
            sess.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    client = TestClient(app)
    client.current_user_id = current_user_id  # type: ignore[attr-defined]
    return client, session_factory, engine, ids


def test_empty_wardrobe_incomplete_dna_and_no_fabricated_budget(tmp_path: Path) -> None:
    client, session_factory, engine, _ids = _setup_phase193_env(tmp_path)
    try:
        # Charlie has 0 items, no Style DNA, and no budget configured
        db = session_factory()
        try:
            with transaction_scope(db):
                charlie = create_user(
                    db,
                    name="Charlie Empty",
                    email="charlie.empty@stylesense.test",
                    password_hash="not-used",
                    is_active=True,
                )
                charlie_id = charlie.id
        finally:
            db.close()

        client.current_user_id["value"] = charlie_id  # type: ignore[attr-defined]
        res = client.post(
            "/api/v1/shopping/plan",
            json={"mode": "gap_analysis", "use_ai": False, "allow_fallback": True},
        )
        assert res.status_code == 200
        body = res.json()
        assert body["generation_mode"] == "rule_based"
        assert body["wardrobe_stats"]["total_active_items"] == 0
        assert body["wardrobe_stats"]["data_sufficiency"] == "empty"
        assert body["budget_summary"]["has_budget"] is False
        assert body["budget_summary"]["total_budget"] is None
        assert body["budget_summary"]["total_allocated"] is None
        for concept in body["concepts"]:
            assert concept["compatible_item_ids"] == []
            assert concept["estimated_new_outfits"] == 0
            assert concept["allocated_budget"] is None
    finally:
        engine.dispose()


def test_gap_analysis_duplicate_prevention_capsule_budget_and_ownership(tmp_path: Path) -> None:
    client, session_factory, engine, ids = _setup_phase193_env(tmp_path)
    try:
        # Foreign clothing ID rejected via OwnershipViolationError -> 404 anti-enumeration
        bad_res = client.post(
            "/api/v1/shopping/plan",
            json={
                "mode": "shop_the_outfit",
                "selected_clothing_item_ids": [ids["bob_item_id"]],
                "use_ai": False,
            },
        )
        assert bad_res.status_code == 404

        # Nonexistent clothing ID rejected with 404
        missing_res = client.post(
            "/api/v1/shopping/plan",
            json={
                "mode": "shop_the_outfit",
                "selected_clothing_item_ids": [999999],
                "use_ai": False,
            },
        )
        assert missing_res.status_code == 404

        # Shop the Outfit with saved outfit_id succeeds and returns closet garment previews
        outfit_res = client.post(
            "/api/v1/shopping/plan",
            json={
                "mode": "shop_the_outfit",
                "outfit_id": ids["outfit_id"],
                "occasion": "Work",
                "total_budget": 600000,
                "platform": "all",
                "use_ai": False,
            },
        )
        assert outfit_res.status_code == 200
        o_body = outfit_res.json()
        assert len(o_body["selected_anchor_garments"]) == 2
        assert o_body["selected_anchor_garments"][0]["image_url"] == "private://closet/1"
        assert o_body["budget_summary"]["has_budget"] is True
        assert o_body["budget_summary"]["total_budget"] == 600000
        assert o_body["budget_summary"]["total_allocated"] <= 600000
        assert (
            o_body["budget_summary"]["total_allocated"]
            + o_body["budget_summary"]["remaining_budget"]
            == 600000
        )
        for concept in o_body["concepts"]:
            domains = {urlparse(link["url"]).netloc for link in concept["merchant_links"]}
            assert domains == {"www.amazon.in", "www.myntra.com", "www.ajio.com"}

        # Duplicate detection + AI candidate grounding + malformed fallback
        class _FakeDuplicateAndBadAi:
            def is_configured(self) -> bool:
                return True

            def plan_shopping(self, **_kwargs: object) -> AIShoppingPlanResult:
                return AIShoppingPlanResult(
                    summary="Wardrobe-grounded AI picks.",
                    concepts=[
                        ShoppingPlanConceptResult(
                            title="Navy Cotton Shirt",
                            category="top",
                            suggested_colors=["Navy"],
                            priority="high",
                            occasions=["Work"],
                            styling_rationale="Classic navy work shirt.",
                            versatility_note="Pairs with chinos.",
                            compatible_item_ids=[ids["chinos_id"], ids["bob_item_id"], 888888],
                            search_keywords="navy cotton work shirt",
                        ),
                        ShoppingPlanConceptResult(
                            title="Olive Cotton Layering Jacket",
                            category="outerwear",
                            suggested_colors=["Olive"],
                            priority="high",
                            occasions=["Smart Casual"],
                            styling_rationale="Fills outerwear gap across tops and chinos.",
                            versatility_note="Adds layering across existing tops and bottoms.",
                            compatible_item_ids=[ids["shirt_id"], ids["chinos_id"]],
                            search_keywords="olive cotton casual jacket",
                        ),
                    ],
                    model="fake-groq",
                    sources=[{"title": "Capsule Styling"}],
                )

        db = session_factory()
        try:
            ai_plan = plan_shopping_for_user(
                db,
                ids["alice_id"],
                ShoppingPlanRequest(mode="capsule", total_budget=450000, use_ai=True, allow_fallback=True),
                ai_client=_FakeDuplicateAndBadAi(),  # type: ignore[arg-type]
            )
            assert ai_plan.generation_mode == "ai"
            assert ai_plan.total_allocated <= 450000
            dup_card = ai_plan.concepts[0]
            assert dup_card.duplicate_warning is not None
            assert dup_card.priority == "medium"  # lowered from high
            assert ids["bob_item_id"] not in dup_card.compatible_item_ids
            assert 888888 not in dup_card.compatible_item_ids

            outerwear_card = ai_plan.concepts[1]
            # Alice owns 2 compatible tops and 1 compatible bottom -> 2 validated new combinations
            assert outerwear_card.estimated_new_outfits == 2

            # Malformed/timeout AI cleanly falls back to rule-based
            class _TimeoutAi:
                def is_configured(self) -> bool:
                    return True

                def plan_shopping(self, **_kwargs: object) -> AIShoppingPlanResult:
                    raise AIProviderTimeoutError("Timed out")

            fb_plan = plan_shopping_for_user(
                db,
                ids["alice_id"],
                ShoppingPlanRequest(mode="comprehensive", total_budget=300000, use_ai=True, allow_fallback=True),
                ai_client=_TimeoutAi(),  # type: ignore[arg-type]
            )
            assert fb_plan.generation_mode == "rule_based_fallback"
            assert fb_plan.total_allocated <= 300000

            class _InvalidAi:
                def is_configured(self) -> bool:
                    return True

                def plan_shopping(self, **_kwargs: object) -> AIShoppingPlanResult:
                    raise AIProviderInvocationError("Malformed JSON")

            fb_bad = plan_shopping_for_user(
                db,
                ids["alice_id"],
                ShoppingPlanRequest(mode="comprehensive", use_ai=True, allow_fallback=True),
                ai_client=_InvalidAi(),  # type: ignore[arg-type]
            )
            assert fb_bad.generation_mode == "rule_based_fallback"
        finally:
            db.close()

        # Direct budget arithmetic edge-case test
        dummy_concepts = [
            PlannedConceptData("c1", "A", "outerwear", "high", "r", None, [], [], [], [], 0, None, None, None, None, "INR", "kw", "Rule-Based Wardrobe Concept", []),
            PlannedConceptData("c2", "B", "accessory", "low", "r", None, [], [], [], [], 0, None, None, None, None, "INR", "kw2", "Rule-Based Wardrobe Concept", []),
        ]
        allocated, remaining = allocate_smart_budget(dummy_concepts, 150000, "INR")
        assert allocated == 150000
        assert remaining == 0
    finally:
        engine.dispose()


def test_saved_concepts_crud_idempotency_isolation_and_wishlist_coexistence(
    tmp_path: Path,
) -> None:
    client, session_factory, engine, ids = _setup_phase193_env(tmp_path)
    try:
        # 1. Idempotent concept bookmarking
        payload = {
            "title": "Olive Cotton Overshirt",
            "category": "outerwear",
            "priority": "high",
            "suggested_colors": ["Olive"],
            "occasions": ["Smart Casual"],
            "rationale": "Pairs across white and navy staples.",
            "search_keywords": "olive cotton casual overshirt",
            "suggested_budget_min": 200000,
            "suggested_budget_max": 300000,
            "currency": "INR",
            "compatible_item_ids": [ids["shirt_id"]],
            "notes": "Look for matte cotton twill.",
        }
        r1 = client.post("/api/v1/shopping/concepts", json=payload)
        assert r1.status_code == 201
        concept_id = r1.json()["id"]

        r2 = client.post("/api/v1/shopping/concepts", json={**payload, "notes": "Updated note"})
        assert r2.status_code == 201
        assert r2.json()["id"] == concept_id  # idempotent upsert
        assert len(r2.json()["merchant_links"]) == 3

        # 2. List & Patch
        listed = client.get("/api/v1/shopping/concepts")
        assert listed.status_code == 200
        assert listed.json()["count"] == 1

        patched = client.patch(
            f"/api/v1/shopping/concepts/{concept_id}",
            json={"notes": "Wait for seasonal sale"},
        )
        assert patched.status_code == 200
        assert patched.json()["notes"] == "Wait for seasonal sale"

        # 3. Cross-user isolation: Bob cannot read, patch, or delete Alice's saved concept
        client.current_user_id["value"] = ids["bob_id"]  # type: ignore[attr-defined]
        assert client.get("/api/v1/shopping/concepts").json()["count"] == 0
        assert client.patch(
            f"/api/v1/shopping/concepts/{concept_id}",
            json={"notes": "Hijack"},
        ).status_code == 404
        assert client.delete(f"/api/v1/shopping/concepts/{concept_id}").status_code == 404

        # 4. Existing product WishlistItem coexists independently with SavedShoppingConcept
        client.current_user_id["value"] = ids["alice_id"]  # type: ignore[attr-defined]
        db = session_factory()
        try:
            with transaction_scope(db):
                p = upsert_product(
                    db,
                    name="Authorized Product",
                    category="top",
                    product_url="https://authorized.example.test/products/1",
                    price=199900,
                    source="official_merchant_feed",
                )
                add_to_wishlist(db, ids["alice_id"], p.id, notes="Real catalog bookmark")
                prod_id = p.id
        finally:
            db.close()

        assert client.get("/api/v1/shopping").json()["count"] == 1
        assert client.get("/api/v1/shopping/concepts").json()["count"] == 1

        # Deleting concept leaves product wishlist untouched
        assert client.delete(f"/api/v1/shopping/concepts/{concept_id}").status_code == 200
        wl_after = client.get("/api/v1/shopping").json()
        assert wl_after["count"] == 1
        assert wl_after["items"][0]["product_id"] == prod_id

        db_chk = session_factory()
        try:
            assert db_chk.scalars(select(SavedShoppingConcept)).all() == []
        finally:
            db_chk.close()
    finally:
        engine.dispose()
