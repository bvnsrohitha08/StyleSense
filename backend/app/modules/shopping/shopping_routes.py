"""FastAPI routes for the authenticated user's shopping list."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_active_user, get_db
from app.modules.auth.models import User
from app.modules.shopping.shopping_controller import (
    add_shopping_item_controller,
    delete_saved_concept_controller,
    delete_shopping_item_controller,
    discover_shopping_controller,
    get_shopping_item_controller,
    list_saved_concepts_controller,
    list_shopping_items_controller,
    list_shopping_providers_controller,
    plan_shopping_controller,
    recommend_shopping_controller,
    save_concept_controller,
    update_saved_concept_controller,
    update_shopping_item_controller,
    update_shopping_item_status_controller,
)
from app.modules.shopping.shopping_validation import (
    SavedShoppingConceptCreateRequest,
    SavedShoppingConceptResponse,
    SavedShoppingConceptUpdateRequest,
    ShoppingDiscoveryRequest,
    ShoppingDiscoveryResponse,
    ShoppingItemCreateRequest,
    ShoppingItemResponse,
    ShoppingItemStatus,
    ShoppingItemStatusRequest,
    ShoppingItemUpdateRequest,
    ShoppingPlanRequest,
    ShoppingPlanResponse,
    ShoppingProvidersResponse,
    ShoppingRecommendationRequest,
    ShoppingRecommendationResponse,
)
from app.schemas.common import MessageResponse, PaginatedResponse

router = APIRouter(prefix="/shopping", tags=["Shopping"])


@router.get(
    "",
    response_model=PaginatedResponse[ShoppingItemResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_shopping_items(
    item_status: ShoppingItemStatus | None = Query(default=None, alias="status"),
    category: str | None = Query(default=None, max_length=100),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ShoppingItemResponse]:
    """Retrieve the authenticated user's shopping list items."""
    return list_shopping_items_controller(
        db,
        current_user.id,
        status=item_status,
        category=category,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=ShoppingItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_my_shopping_item(
    payload: ShoppingItemCreateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ShoppingItemResponse:
    """Add a catalog product to the authenticated user's shopping list."""
    return add_shopping_item_controller(db, current_user.id, payload)


@router.get(
    "/providers",
    response_model=ShoppingProvidersResponse,
    status_code=status.HTTP_200_OK,
)
def get_shopping_providers(
    _current_user: User = Depends(get_current_active_user),
) -> ShoppingProvidersResponse:
    """Return read-only catalog provider, Explore Stores, and authorization status metadata."""
    return list_shopping_providers_controller()


@router.post(
    "/plan",
    response_model=ShoppingPlanResponse,
    status_code=status.HTTP_200_OK,
)
def plan_my_wardrobe_shopping(
    payload: ShoppingPlanRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ShoppingPlanResponse:
    """Generate personalized gap analysis, outfit completion, budget allocation, and capsule concepts."""
    return plan_shopping_controller(db, current_user.id, payload)


@router.get(
    "/concepts",
    response_model=PaginatedResponse[SavedShoppingConceptResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_saved_shopping_concepts(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[SavedShoppingConceptResponse]:
    """List saved shopping concept bookmarks owned by the authenticated user."""
    return list_saved_concepts_controller(db, current_user.id, limit=limit, offset=offset)


@router.post(
    "/concepts",
    response_model=SavedShoppingConceptResponse,
    status_code=status.HTTP_201_CREATED,
)
def save_my_shopping_concept(
    payload: SavedShoppingConceptCreateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> SavedShoppingConceptResponse:
    """Idempotently bookmark a personalized shopping concept for the authenticated user."""
    return save_concept_controller(db, current_user.id, payload)


@router.patch(
    "/concepts/{concept_id}",
    response_model=SavedShoppingConceptResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_saved_shopping_concept(
    payload: SavedShoppingConceptUpdateRequest,
    concept_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> SavedShoppingConceptResponse:
    """Update optional notes on a saved shopping concept owned by the authenticated user."""
    return update_saved_concept_controller(db, current_user.id, concept_id, payload)


@router.delete(
    "/concepts/{concept_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def delete_my_saved_shopping_concept(
    concept_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Remove an owned saved shopping concept bookmark."""
    return delete_saved_concept_controller(db, current_user.id, concept_id)


@router.get(
    "/{product_id}",
    response_model=ShoppingItemResponse,
    status_code=status.HTTP_200_OK,
)
def get_my_shopping_item(
    product_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ShoppingItemResponse:
    """Retrieve a single shopping list item owned by the authenticated user."""
    return get_shopping_item_controller(db, current_user.id, product_id)


@router.patch(
    "/{product_id}",
    response_model=ShoppingItemResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_shopping_item(
    payload: ShoppingItemUpdateRequest,
    product_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ShoppingItemResponse:
    """Update notes or status on a shopping list item owned by the authenticated user."""
    return update_shopping_item_controller(db, current_user.id, product_id, payload)


@router.patch(
    "/{product_id}/status",
    response_model=ShoppingItemResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_shopping_item_status(
    payload: ShoppingItemStatusRequest,
    product_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ShoppingItemResponse:
    """Mark an owned shopping list item as purchased or pending."""
    return update_shopping_item_status_controller(db, current_user.id, product_id, payload)


@router.post(
    "/recommendations",
    response_model=ShoppingRecommendationResponse,
    status_code=status.HTTP_200_OK,
)
def recommend_my_shopping_products(
    payload: ShoppingRecommendationRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ShoppingRecommendationResponse:
    """Generate personalized AI or rule-based shopping picks over verified catalog items."""
    return recommend_shopping_controller(db, current_user.id, payload)


@router.post(
    "/discover",
    response_model=ShoppingDiscoveryResponse,
    status_code=status.HTTP_200_OK,
)
def discover_my_multi_store_shopping(
    payload: ShoppingDiscoveryRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ShoppingDiscoveryResponse:
    """Generate personalized clothing discovery ideas with deterministic external store search links."""
    return discover_shopping_controller(db, current_user.id, payload)


@router.delete(
    "/{product_id}",
    response_model=MessageResponse,
    status_code=status.HTTP_200_OK,
)
def delete_my_shopping_item(
    product_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Remove an item from the authenticated user's shopping list."""
    return delete_shopping_item_controller(db, current_user.id, product_id)
