"""Targeted tests for Phase 19.2 hybrid shopping provider architecture and sync CLI."""

from __future__ import annotations

from collections.abc import Generator
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path
import subprocess
import sys

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
import httpx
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
from app.modules.shopping.models import Product, WishlistItem
from app.modules.shopping.providers import (
    AffiliateFeedProvider,
    AmazonCreatorsApiProvider,
    CuratedCatalogProvider,
    MERCHANT_FEED_SPECS,
    MerchantFeedSpec,
    OfficialMerchantFeedProvider,
    list_merchant_feed_authorizations,
    list_provider_capabilities,
    normalize_merchant_feed_item,
    parse_inr_price_to_paise,
    validate_approved_https_url,
)
from app.modules.shopping.repository import add_to_wishlist, upsert_product
from app.modules.shopping.shopping_controller import compute_product_attribution
from app.modules.shopping.shopping_service import discover_shopping_for_user, recommend_shopping_for_user
from app.modules.shopping.shopping_validation import (
    ShoppingDiscoveryRequest,
    ShoppingRecommendationRequest,
)
from app.services.ai_client_service import (
    AIShoppingRecommendationsResult,
    ShoppingSuggestionResult,
)
from app.services.database_service import transaction_scope
from scripts import start as startup_script
from scripts.seed_reference_data import run_reference_seed
from scripts.sync_shopping_catalog import main as sync_cli_main, sync_catalog

_TEST_JWT_SECRET = "stylesense-test-only-shopping-provider-jwt-key-32-chars"


@pytest.fixture(autouse=True)
def _isolated_test_jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """Ensure tests run independently of any local .env JWT_SECRET_KEY."""
    monkeypatch.setattr(settings, "jwt_secret_key", _TEST_JWT_SECRET)


def _setup_temp_app(tmp_path: Path) -> tuple[TestClient, sessionmaker[Session], Engine, int]:
    db_file = tmp_path / "shopping_providers.db"
    alembic_cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_cfg.set_main_option("sqlalchemy.url", f"sqlite:///{db_file.as_posix()}")
    command.upgrade(alembic_cfg, "head")

    engine = create_db_engine(f"sqlite:///{db_file.as_posix()}", enable_wal=False)
    session_factory = create_session_factory(engine)
    db = session_factory()
    try:
        with transaction_scope(db):
            user = create_user(
                db,
                name="Provider Tester",
                email="provider.tester@stylesense.test",
                password_hash="not-used",
                is_active=True,
            )
            create_clothing_item(db, user.id, name="White Linen Shirt", category="top", color="White")
            user_id = user.id
    finally:
        db.close()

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
            u = sess.get(User, user_id)
            assert u is not None
            return u
        finally:
            sess.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_current_user] = override_user
    return TestClient(app), session_factory, engine, user_id


def test_default_providers_fail_closed_and_curated_snapshot_works() -> None:
    assert len(MERCHANT_FEED_SPECS) == 8
    for spec in MERCHANT_FEED_SPECS.values():
        assert spec.authorized is False
        assert len(spec.authorization_blocker) > 15

    # Registry specs cannot be accidentally mutated in-place at runtime
    with pytest.raises(TypeError):
        MERCHANT_FEED_SPECS["rare_rabbit"] = None  # type: ignore[index]

    official = OfficialMerchantFeedProvider()
    assert official.is_enabled is False
    assert official._resolve_dns is True
    res = official.fetch_products(limit=20)
    assert res.status == "disabled_pending_authorization"
    assert res.items == []

    creators = AmazonCreatorsApiProvider()
    assert creators.is_enabled is False
    assert creators.fetch_products().items == []

    affiliate = AffiliateFeedProvider()
    assert affiliate.is_enabled is False
    assert affiliate.fetch_products().items == []

    caps = {c.provider_id: c for c in list_provider_capabilities()}
    assert caps["curated_catalog"].is_enabled is False
    assert caps["official_merchant_feed"].is_enabled is False
    assert len(list_merchant_feed_authorizations()) == 8

    # CuratedCatalogProvider also suppresses unresolved curated items safely
    curated_res = CuratedCatalogProvider().fetch_products(limit=50)
    assert curated_res.status == "disabled_pending_authorization"
    assert curated_res.items == []
    assert curated_res.rejected_count == 28

    # CLI refuses unauthorized providers without DB writes
    assert sync_cli_main(["--provider", "official_merchant_feed", "--dry-run"]) == 0
    assert sync_cli_main(["--provider", "unknown_provider"]) == 1


def test_url_allowlist_ssrf_and_inr_variant_normalization() -> None:
    # Unsafe schemes, foreign hosts, and private IPs rejected
    for bad_url in (
        "http://example.test/products/a",
        "https://evil.example/products/a",
        "https://127.0.0.1/products/a",
        "https://169.254.169.254/latest/meta-data",
        "https://user:pass@approved.test/products/a",
    ):
        with pytest.raises(ValueError):
            validate_approved_https_url(bad_url, approved_hosts=("approved.test",))

    assert (
        validate_approved_https_url("https://approved.test/products/ok", approved_hosts=("approved.test",))
        == "https://approved.test/products/ok"
    )

    assert parse_inr_price_to_paise("2499.50") == 249950
    assert parse_inr_price_to_paise("1,999") == 199900
    assert parse_inr_price_to_paise(-10) is None
    assert parse_inr_price_to_paise("invalid") is None
    assert parse_inr_price_to_paise(True) is None

    spec = MerchantFeedSpec(
        merchant_id="synthetic_brand",
        display_name="Synthetic Brand",
        approved_hosts=("shop.synthetic.test",),
        feed_url="https://shop.synthetic.test/products.json",
        authorized=True,
        authorization_blocker="",
    )
    now = datetime(2026, 12, 9, 0, 0, tzinfo=timezone.utc)

    # Variant range & explicit availability preserved without inventing colors
    range_item = normalize_merchant_feed_item(
        {
            "id": 9001,
            "title": "Handloom Linen Overshirt",
            "handle": "handloom-linen-overshirt",
            "vendor": "Synthetic Brand",
            "product_type": "Outerwear",
            "body_html": "<p>Breathable cotton linen blend.</p>",
            "tags": ["Minimalist", "Summer"],
            "variants": [
                {"price": "2499.00", "available": False},
                {"price": "2999.00", "available": True},
            ],
            "images": [{"src": "https://cdn.synthetic.test/shirt.jpg"}],
        },
        spec=spec,
        fetched_at=now,
    )
    assert range_item.current_price == 249900
    assert range_item.price_max == 299900
    assert range_item.price_precision == "range"
    assert range_item.availability == "in_stock"
    assert range_item.color is None
    assert range_item.category == "outerwear"
    assert range_item.description == "Breathable cotton linen blend."

    # Missing explicit availability stays unknown; uniform price -> exact
    unknown_avail = normalize_merchant_feed_item(
        {
            "id": 9002,
            "title": "Classic Poplin Shirt",
            "handle": "classic-poplin-shirt",
            "variants": [{"price": "1999.00"}],
        },
        spec=spec,
        fetched_at=now,
    )
    assert unknown_avail.current_price == 199900
    assert unknown_avail.price_precision == "exact"
    assert unknown_avail.availability == "unknown"


def test_sync_idempotency_rate_limit_redirect_rejection_and_wishlist_preservation(
    tmp_path: Path,
) -> None:
    client, session_factory, engine, user_id = _setup_temp_app(tmp_path)
    try:
        spec = MerchantFeedSpec(
            merchant_id="authorized_demo_merchant",
            display_name="Authorized Demo Merchant",
            approved_hosts=("merchant.test",),
            feed_url="https://merchant.test/products.json",
            authorized=True,
            authorization_blocker="",
            rate_limit_seconds=0.0,
        )

        payload_page_1 = {
            "products": [
                {
                    "id": "ext-101",
                    "title": "Tailored Beige Chino",
                    "handle": "tailored-beige-chino",
                    "vendor": "Authorized Demo Merchant",
                    "product_type": "Bottoms",
                    "color": "Beige",
                    "variants": [
                        {"price": "2299.00", "available": True},
                        {"price": "2599.00", "available": True},
                    ],
                    "images": [{"src": "https://cdn.merchant.test/chino.jpg"}],
                },
                {
                    # Duplicate external id should be deduplicated
                    "id": "ext-101",
                    "title": "Tailored Beige Chino Duplicate",
                    "handle": "tailored-beige-chino-dup",
                    "variants": [{"price": "2299.00", "available": True}],
                },
                {
                    # Malformed missing title rejected
                    "id": "bad-102",
                    "handle": "missing-title",
                },
            ]
        }

        def ok_handler(request: httpx.Request) -> httpx.Response:
            if "page=1" in str(request.url):
                return httpx.Response(200, json=payload_page_1)
            return httpx.Response(200, json={"products": []})

        # Dry run must not insert records
        with httpx.Client(transport=httpx.MockTransport(ok_handler)) as hc:
            provider = OfficialMerchantFeedProvider(
                specs={"authorized_demo_merchant": spec},
                http_client=hc,
                pacing_sleep=False,
            )
            dry_summary = sync_catalog(
                provider_id="official_merchant_feed",
                provider=provider,
                session_factory=session_factory,
                dry_run=True,
            )
        assert dry_summary.created == 1
        assert dry_summary.rejected == 1

        db0 = session_factory()
        try:
            assert db0.scalars(select(Product)).all() == []
        finally:
            db0.close()

        # First real sync creates product; attach wishlist FK
        with httpx.Client(transport=httpx.MockTransport(ok_handler)) as hc:
            provider = OfficialMerchantFeedProvider(
                specs={"authorized_demo_merchant": spec},
                http_client=hc,
                pacing_sleep=False,
            )
            summary1 = sync_catalog(
                provider_id="official_merchant_feed",
                provider=provider,
                session_factory=session_factory,
                dry_run=False,
            )
        assert summary1.created == 1
        assert summary1.rejected == 1

        db1 = session_factory()
        try:
            prod = db1.scalars(select(Product)).one()
            original_id = prod.id
            original_verified = prod.last_verified_at
            with transaction_scope(db1):
                add_to_wishlist(db1, user_id, prod.id, notes="Preserve across refreshes")
        finally:
            db1.close()

        # Simulate HTTP 429 rate-limit with Retry-After and redirect SSRF block -> preserves existing DB state
        def rate_limit_handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(429, headers={"Retry-After": "120"})

        with httpx.Client(transport=httpx.MockTransport(rate_limit_handler)) as hc:
            provider_rl = OfficialMerchantFeedProvider(
                specs={"authorized_demo_merchant": spec},
                http_client=hc,
                pacing_sleep=False,
            )
            rl_res = provider_rl.fetch_products(limit=10)
            assert rl_res.rate_limited is True
            assert rl_res.retry_after_seconds == 120
            rl_summary = sync_catalog(
                provider_id="official_merchant_feed",
                provider=provider_rl,
                session_factory=session_factory,
            )
        assert rl_summary.created == 0
        assert rl_summary.updated == 0

        # Redirect to non-approved host blocked cleanly
        def redirect_handler(_request: httpx.Request) -> httpx.Response:
            return httpx.Response(302, headers={"Location": "https://127.0.0.1/steal.json"})

        with httpx.Client(transport=httpx.MockTransport(redirect_handler)) as hc:
            provider_redir = OfficialMerchantFeedProvider(
                specs={"authorized_demo_merchant": spec},
                http_client=hc,
                pacing_sleep=False,
            )
            redir_res = provider_redir.fetch_products(limit=10)
            assert redir_res.items == []
            assert redir_res.rejected_count >= 1

        # Timeout leaves existing record, price, timestamp, and wishlist FK untouched
        def timeout_handler(_request: httpx.Request) -> httpx.Response:
            raise httpx.ReadTimeout("Timed out")

        with httpx.Client(transport=httpx.MockTransport(timeout_handler)) as hc:
            provider_to = OfficialMerchantFeedProvider(
                specs={"authorized_demo_merchant": spec},
                http_client=hc,
                pacing_sleep=False,
            )
            to_res = provider_to.fetch_products(limit=10)
            assert to_res.items == []

        db2 = session_factory()
        try:
            prod_after = db2.get(Product, original_id)
            assert prod_after is not None
            assert prod_after.is_active is True
            assert prod_after.price == 229900
            assert prod_after.last_verified_at == original_verified
            assert len(db2.scalars(select(WishlistItem)).all()) == 1
        finally:
            db2.close()

        # HTTP routes preserve merchant filter, freshness, price_max, price_precision, and wishlist data
        route_res = client.get("/api/v1/products?merchant=authorized_demo_merchant")
        assert route_res.status_code == 200
        items = route_res.json()["items"]
        assert len(items) == 1
        assert items[0]["merchant"] == "authorized_demo_merchant"
        assert items[0]["availability"] == "in_stock"
        assert items[0]["freshness_status"] == "recent"
        assert items[0]["price"] == 229900
        assert items[0]["price_max"] == 259900
        assert items[0]["price_precision"] == "range"

        wl_res = client.get("/api/v1/shopping")
        assert wl_res.status_code == 200
        wl_items = wl_res.json()["items"]
        assert len(wl_items) == 1
        assert wl_items[0]["price_max"] == 259900
        assert wl_items[0]["price_precision"] == "range"

        prov_res = client.get("/api/v1/shopping/providers")
        assert prov_res.status_code == 200
        prov_body = prov_res.json()
        assert len(prov_body["catalog_providers"]) == 4
        assert len(prov_body["explore_stores_platforms"]) == 3
        assert "feed_url" not in json.dumps(prov_body)
        assert "api_key" not in json.dumps(prov_body).lower()
    finally:
        engine.dispose()


def test_freshness_attribution_migration_ai_grounding_and_discovery_preserved(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Verify upgrading from pre-Phase-19.2 revision b9d2f4e18a10 -> c4e8a2f19d03
    # preserves existing Product IDs & WishlistItem FKs, and suppresses unresolved rows safely.
    upgrade_db = tmp_path / "upgrade_preserve.db"
    cfg_up = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg_up.set_main_option("sqlalchemy.url", f"sqlite:///{upgrade_db.as_posix()}")
    command.upgrade(cfg_up, "b9d2f4e18a10")

    pre_engine = create_db_engine(f"sqlite:///{upgrade_db.as_posix()}", enable_wal=False)
    try:
        from sqlalchemy import text

        with pre_engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO users (id, name, email, password_hash, is_active, token_version) "
                    "VALUES (10, 'Legacy Buyer', 'legacy.buyer@stylesense.test', 'pw', 1, 1)"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO products (id, name, category, description, price, currency, "
                    "product_url, image_url, source, is_active) VALUES "
                    "(77, 'Existing Shirt', 'top', 'Private copy', 349900, 'INR', "
                    "'https://thehouseofrare.com/products/oxfom-ss27-mens-shirt-light-blue', "
                    "'https://cdn.shopify.com/private.webp', 'curated_catalog', 1)"
                )
            )
            conn.execute(
                text(
                    "INSERT INTO wishlist_items (user_id, product_id, notes, status) "
                    "VALUES (10, 77, 'Saved pre-migration', 'pending')"
                )
            )
    finally:
        pre_engine.dispose()

    command.upgrade(cfg_up, "head")
    post_engine = create_db_engine(f"sqlite:///{upgrade_db.as_posix()}", enable_wal=False)
    post_sf = create_session_factory(post_engine)
    try:
        code_up, counts_up = run_reference_seed(session_factory=post_sf)
        assert code_up == 0
        assert counts_up["curated_products"]["updated"] == 1
        with post_sf() as check_db:
            kept_prod = check_db.get(Product, 77)
            assert kept_prod is not None
            assert kept_prod.is_active is False
            assert kept_prod.image_url is None
            assert kept_prod.description is None
            wl_row = check_db.scalars(select(WishlistItem)).one()
            assert wl_row.product_id == 77
            assert wl_row.notes == "Saved pre-migration"
    finally:
        post_engine.dispose()

    # Verify production startup script applies migration c4e8a2f19d03 and seeds 0 unpermitted products
    startup_db = tmp_path / "startup_prod.db"
    env_prod = os.environ.copy()
    env_prod.update(
        {
            "APP_ENV": "production",
            "JWT_SECRET_KEY": _TEST_JWT_SECRET,
            "DATABASE_URL": f"sqlite:///{startup_db.as_posix()}",
            "CORS_ORIGINS": "https://style-sense-seven.vercel.app",
            "FRONTEND_BASE_URL": "https://style-sense-seven.vercel.app",
        }
    )
    proc = subprocess.run(
        [sys.executable, "-c", "from scripts.start import prepare_database; prepare_database()"],
        cwd=str(BACKEND_DIR),
        env=env_prod,
        check=True,
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0

    prod_engine = create_db_engine(f"sqlite:///{startup_db.as_posix()}", enable_wal=False)
    try:
        from sqlalchemy import text

        with prod_engine.connect() as conn:
            rev = conn.execute(text("SELECT version_num FROM alembic_version")).scalar_one()
            assert rev == "d2f7c1a904e1"
            prod_count = conn.execute(text("SELECT COUNT(*) FROM products")).scalar_one()
            assert prod_count == 0
            aes_count = conn.execute(text("SELECT COUNT(*) FROM aesthetics")).scalar_one()
            assert aes_count == 12
            brand_count = conn.execute(text("SELECT COUNT(*) FROM brands")).scalar_one()
            assert brand_count == 16
    finally:
        prod_engine.dispose()

    client, session_factory, engine, user_id = _setup_temp_app(tmp_path)
    try:
        # Insert permitted synthetic products in DB for AI grounding & merchant filter checks
        db_seed = session_factory()
        try:
            with transaction_scope(db_seed):
                for idx in range(1, 6):
                    upsert_product(
                        db_seed,
                        name=f"Synthetic Cotton Shirt {idx}",
                        category="top",
                        product_url=f"https://authorized.example.test/products/shirt-{idx}",
                        merchant="authorized_brand",
                        external_product_id=f"auth-{idx}",
                        availability="in_stock",
                        price=249900,
                        price_max=289900 if idx == 1 else None,
                        price_precision="range" if idx == 1 else "exact",
                        source="official_merchant_feed",
                        last_verified_at=datetime.now(timezone.utc),
                    )
        finally:
            db_seed.close()

        # Stale vs recent freshness attribution
        stale_prod = Product(
            name="Old Feed Item",
            category="top",
            product_url="https://merchant.test/products/old",
            source="official_merchant_feed",
            last_verified_at=(datetime.now(timezone.utc) - timedelta(hours=48)).replace(tzinfo=None),
            is_active=True,
        )
        assert compute_product_attribution(stale_prod)[2] == "stale"

        curated_prod = Product(
            name="Snapshot Item",
            category="top",
            product_url="https://thehouseofrare.com/products/snap",
            source="curated_catalog",
            last_verified_at=(datetime.now(timezone.utc) - timedelta(days=30)).replace(tzinfo=None),
            is_active=True,
        )
        assert compute_product_attribution(curated_prod)[2] == "curated_snapshot"

        # AI returning non-candidate ID triggers safe deterministic fallback without invented products
        class _HallucinatingAiClient:
            def is_configured(self) -> bool:
                return True

            def recommend_shopping(self, **_kwargs: object) -> AIShoppingRecommendationsResult:
                return AIShoppingRecommendationsResult(
                    recommendations=[
                        ShoppingSuggestionResult(
                            product_id=99999999,
                            rationale="Invented product",
                            match_reasons=["Hallucinated"],
                            compatibility_score=0.95,
                        )
                    ],
                    model="fake-llm",
                    sources=[],
                )

        db = session_factory()
        try:
            rec_res = recommend_shopping_for_user(
                db,
                user_id,
                ShoppingRecommendationRequest(max_recommendations=4, use_ai=True, allow_fallback=True),
                ai_client=_HallucinatingAiClient(),  # type: ignore[arg-type]
            )
            assert rec_res.generation_mode == "rule_based_fallback"
            assert len(rec_res.recommendations) == 4
            assert all(r.product.id != 99999999 for r in rec_res.recommendations)

            # Explore Stores deterministic links preserved
            disc_res = discover_shopping_for_user(
                db,
                user_id,
                ShoppingDiscoveryRequest(platform="all", use_ai=False, allow_fallback=True),
            )
            assert disc_res.generation_mode == "rule_based"
            assert len(disc_res.suggestions) >= 4
            for card in disc_res.suggestions:
                assert {link.merchant_id for link in card.merchant_links} == {
                    "amazon_india",
                    "myntra",
                    "ajio",
                }
        finally:
            db.close()

        # Public products filter on merchant works cleanly & suppresses inactive wishlist images
        filtered = client.get("/api/v1/products?merchant=authorized_brand&limit=20")
        assert filtered.status_code == 200
        assert filtered.json()["count"] == 5

        db_wl = session_factory()
        try:
            with transaction_scope(db_wl):
                suppressed_prod = upsert_product(
                    db_wl,
                    name="Suppressed Wishlist Item",
                    category="top",
                    product_url="https://suppressed.example.test/products/1",
                    merchant="rare_rabbit",
                    external_product_id="supp-1",
                    availability="unknown",
                    price=299900,
                    image_url="https://cdn.shopify.com/should-not-leak.jpg",
                    description="Should not leak",
                    source="curated_catalog",
                    is_active=True,
                )
                add_to_wishlist(db_wl, user_id, suppressed_prod.id, notes="Kept safely")
            with transaction_scope(db_wl):
                suppressed_prod.is_active = False
        finally:
            db_wl.close()

        # Public /products excludes suppressed inactive items
        assert client.get("/api/v1/products?merchant=rare_rabbit").json()["count"] == 0
        # Wishlist keeps user's record safely while suppressing image_url & description
        wl_body = client.get("/api/v1/shopping").json()
        assert wl_body["count"] == 1
        assert wl_body["items"][0]["notes"] == "Kept safely"
        assert wl_body["items"][0]["image_url"] is None
        assert wl_body["items"][0]["description"] is None
        assert wl_body["items"][0]["freshness_status"] == "unavailable"
    finally:
        engine.dispose()
