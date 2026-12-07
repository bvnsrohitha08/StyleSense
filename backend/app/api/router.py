"""Versioned API v1 router: public catalog endpoints and representative private contracts."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.config import settings
from app.db.exceptions import RecordNotFoundError
from app.dependencies import get_current_active_user, get_db
from app.modules.auth.auth_routes import router as auth_router
from app.modules.auth.models import User
from app.modules.assistant.assistant_routes import router as assistant_router
from app.modules.calendar.calendar_routes import router as calendar_router
from app.modules.closet.closet_routes import router as closet_router
from app.modules.preferences.preference_routes import router as preference_router
from app.modules.recommendations.recommendation_routes import (
    router as recommendation_router,
)
from app.modules.shopping.shopping_routes import router as shopping_router
from app.modules.style_dna.style_dna_routes import (
    body_analysis_router,
    style_dna_router,
)
from app.modules.preferences.repository import get_preferences, list_brands, search_brands
from app.modules.shopping.models import Product
from app.modules.shopping.repository import list_products
from app.modules.style_dna.repository import get_style_dna, list_aesthetics
from app.schemas.common import (
    AestheticResponse,
    BrandResponse,
    ClothingItemCreate,
    ClothingItemResponse,
    ClothingItemUpdate,
    PaginatedResponse,
    PreferenceResponse,
    ProductResponse,
    StyleDNAResponse,
    UserProfileResponse,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth_router)
api_router.include_router(style_dna_router)
api_router.include_router(body_analysis_router)
api_router.include_router(preference_router)
api_router.include_router(closet_router)
api_router.include_router(recommendation_router)
api_router.include_router(assistant_router)
api_router.include_router(calendar_router)
api_router.include_router(shopping_router)


def _is_demonstration_product(product: Product) -> bool:
    source = (product.source or "").strip().lower()
    url = (product.product_url or "").strip().lower()
    return source == "demo_catalog" or "example.com" in url


def _serialize_product(product: Product) -> ProductResponse:
    is_demo = _is_demonstration_product(product)
    is_verified = (product.last_verified_at is not None) and (not is_demo)
    return ProductResponse(
        id=product.id,
        brand_id=product.brand_id,
        name=product.name,
        category=product.category,
        description=product.description,
        price=product.price,
        currency=product.currency,
        product_url=product.product_url,
        image_url=product.image_url,
        source=product.source,
        last_verified_at=product.last_verified_at,
        is_demonstration=is_demo,
        is_verified=is_verified,
    )


# --- Public catalog endpoints (read-only) ---


@api_router.get(
    "/aesthetics",
    response_model=PaginatedResponse[AestheticResponse],
    tags=["Catalog"],
)
def get_public_aesthetics(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AestheticResponse]:
    """List available fashion aesthetics from the shared catalog."""
    records = list_aesthetics(db, limit=limit, offset=offset)
    items = [AestheticResponse.model_validate(record) for record in records]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


@api_router.get(
    "/brands",
    response_model=PaginatedResponse[BrandResponse],
    tags=["Catalog"],
)
def get_public_brands(
    search: str | None = Query(default=None, max_length=150),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> PaginatedResponse[BrandResponse]:
    """List or search fashion brands from the shared catalog."""
    if search is not None and search.strip():
        records = search_brands(db, search, limit=limit, offset=offset)
    else:
        records = list_brands(db, limit=limit, offset=offset)
    items = [BrandResponse.model_validate(record) for record in records]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


@api_router.get(
    "/products",
    response_model=PaginatedResponse[ProductResponse],
    tags=["Catalog"],
)
def get_public_products(
    category: str | None = Query(default=None, max_length=100),
    brand_id: int | None = Query(default=None, ge=1),
    search: str | None = Query(default=None, max_length=200),
    min_price: int | None = Query(default=None, ge=0),
    max_price: int | None = Query(default=None, ge=0),
    currency: str | None = Query(default=None, min_length=3, max_length=3),
    include_demo: bool = Query(
        default=False,
        description="Include fictional demonstration items (honored only when APP_ENV=development).",
    ),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProductResponse]:
    """List active catalog products while isolating demonstration listings.

    Fictional demonstration products (``demo_catalog`` / ``example.com``) are
    excluded by default and are never exposed outside ``APP_ENV=development``.
    """
    allow_demo = include_demo and settings.app_env.strip().lower() == "development"
    records = list_products(
        db,
        category=category,
        brand_id=brand_id,
        search_query=search,
        min_price=min_price,
        max_price=max_price,
        currency=currency,
        active_only=True,
        exclude_demo=not allow_demo,
        limit=limit,
        offset=offset,
    )
    items = [_serialize_product(record) for record in records]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


# --- Representative authenticated private endpoints ---


@api_router.get(
    "/users/me",
    response_model=UserProfileResponse,
    tags=["Users"],
)
def read_current_user_profile(
    current_user: User = Depends(get_current_active_user),
) -> UserProfileResponse:
    """Return the authenticated active user's safe profile (no password_hash)."""
    return UserProfileResponse.model_validate(current_user)


@api_router.get(
    "/style-dna",
    response_model=StyleDNAResponse,
    tags=["Style DNA"],
)
def read_current_user_style_dna(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> StyleDNAResponse:
    """Retrieve the authenticated user's Style DNA profile."""
    profile = get_style_dna(db, current_user.id)
    if profile is None:
        raise RecordNotFoundError("Style DNA profile not found.")
    return StyleDNAResponse.model_validate(profile)


@api_router.get(
    "/preferences",
    response_model=PreferenceResponse,
    tags=["Preferences"],
)
def read_current_user_preferences(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PreferenceResponse:
    """Retrieve the authenticated user's clothing and budget preferences."""
    pref = get_preferences(db, current_user.id)
    if pref is None:
        raise RecordNotFoundError("Preferences profile not found.")
    return PreferenceResponse.model_validate(pref)


@api_router.get(
    "/closet",
    response_model=PaginatedResponse[ClothingItemResponse],
    tags=["Closet"],
)
def list_my_closet_items(
    category: str | None = Query(default=None, max_length=100),
    color: str | None = Query(default=None, max_length=100),
    fabric: str | None = Query(default=None, max_length=100),
    brand_id: int | None = Query(default=None, ge=1),
    search: str | None = Query(default=None, max_length=150),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ClothingItemResponse]:
    """List active wardrobe items belonging strictly to the authenticated user."""
    records = list_clothing_items(
        db,
        current_user.id,
        category=category,
        color=color,
        fabric=fabric,
        brand_id=brand_id,
        search_query=search,
        include_inactive=False,
        limit=limit,
        offset=offset,
    )
    items = [ClothingItemResponse.model_validate(record) for record in records]
    return PaginatedResponse(items=items, limit=limit, offset=offset, count=len(items))


@api_router.post(
    "/closet",
    response_model=ClothingItemResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Closet"],
)
def create_my_closet_item(
    payload: ClothingItemCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Create a wardrobe item owned by the authenticated user."""
    with transaction_scope(db):
        item = create_clothing_item(
            db,
            current_user.id,
            **payload.model_dump(),
        )
    db.refresh(item)
    return ClothingItemResponse.model_validate(item)


@api_router.get(
    "/closet/{item_id}",
    response_model=ClothingItemResponse,
    tags=["Closet"],
)
def get_my_closet_item(
    item_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Retrieve a single active wardrobe item owned by the authenticated user."""
    item = require_clothing_item(db, current_user.id, item_id, include_inactive=False)
    return ClothingItemResponse.model_validate(item)


@api_router.patch(
    "/closet/{item_id}",
    response_model=ClothingItemResponse,
    tags=["Closet"],
)
def update_my_closet_item(
    item_id: int,
    payload: ClothingItemUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Update allowed fields on a wardrobe item owned by the authenticated user."""
    updates = payload.model_dump(exclude_unset=True)
    with transaction_scope(db):
        item = update_clothing_item(db, current_user.id, item_id, **updates)
    db.refresh(item)
    return ClothingItemResponse.model_validate(item)


@api_router.delete(
    "/closet/{item_id}",
    response_model=ClothingItemResponse,
    tags=["Closet"],
)
def soft_delete_my_closet_item(
    item_id: int,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Soft-delete (deactivate) a wardrobe item owned by the authenticated user."""
    with transaction_scope(db):
        item = deactivate_clothing_item(db, current_user.id, item_id)
    db.refresh(item)
    return ClothingItemResponse.model_validate(item)
