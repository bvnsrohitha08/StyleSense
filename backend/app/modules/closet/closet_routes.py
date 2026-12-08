"""FastAPI routes for the authenticated user's digital wardrobe."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.dependencies import get_current_active_user, get_db
from app.modules.auth.models import User
from app.modules.closet.closet_controller import (
    analyze_closet_item_vision_controller,
    create_closet_item_controller,
    delete_closet_item_controller,
    get_closet_item_controller,
    get_closet_item_image_controller,
    list_closet_items_controller,
    update_closet_item_controller,
    update_closet_item_media_controller,
    upload_closet_item_image_controller,
)
from app.modules.closet.closet_validation import (
    ClosetItemVisionAnalyzeRequest,
    ClosetItemVisionAnalyzeResponse,
    ClothingItemMediaUpdate,
)
from app.schemas.common import (
    ClothingItemCreate,
    ClothingItemResponse,
    ClothingItemUpdate,
    PaginatedResponse,
)

router = APIRouter(prefix="/closet", tags=["Closet"])


@router.get(
    "",
    response_model=PaginatedResponse[ClothingItemResponse],
    status_code=status.HTTP_200_OK,
)
def list_my_closet_items(
    category: str | None = Query(default=None, max_length=100),
    subcategory: str | None = Query(default=None, max_length=100),
    color: str | None = Query(default=None, max_length=100),
    fabric: str | None = Query(default=None, max_length=100),
    size: str | None = Query(default=None, max_length=50),
    brand_id: int | None = Query(default=None, ge=1),
    tag: str | None = Query(default=None, max_length=100),
    occasion: str | None = Query(
        default=None,
        max_length=100,
        description="Filter by occasion tag stored in item tags.",
    ),
    season: str | None = Query(
        default=None,
        max_length=100,
        description="Filter by season tag stored in item tags.",
    ),
    search: str | None = Query(default=None, max_length=150),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ClothingItemResponse]:
    """List active wardrobe items belonging strictly to the authenticated user."""
    return list_closet_items_controller(
        db,
        current_user.id,
        category=category,
        subcategory=subcategory,
        color=color,
        fabric=fabric,
        size=size,
        brand_id=brand_id,
        tag=tag,
        occasion=occasion,
        season=season,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.post(
    "",
    response_model=ClothingItemResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_my_closet_item(
    payload: ClothingItemCreate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Create a wardrobe item owned by the authenticated user."""
    return create_closet_item_controller(db, current_user.id, payload)


@router.get(
    "/{item_id}",
    response_model=ClothingItemResponse,
    status_code=status.HTTP_200_OK,
)
def get_my_closet_item(
    item_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Retrieve a single active wardrobe item owned by the authenticated user."""
    return get_closet_item_controller(db, current_user.id, item_id)


@router.patch(
    "/{item_id}",
    response_model=ClothingItemResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_closet_item(
    payload: ClothingItemUpdate,
    item_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Update allowed fields on a wardrobe item owned by the authenticated user."""
    return update_closet_item_controller(db, current_user.id, item_id, payload)


@router.put(
    "/{item_id}",
    response_model=ClothingItemResponse,
    status_code=status.HTTP_200_OK,
)
def replace_my_closet_item(
    payload: ClothingItemUpdate,
    item_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Update allowed fields on a wardrobe item owned by the authenticated user."""
    return update_closet_item_controller(db, current_user.id, item_id, payload)


@router.patch(
    "/{item_id}/media",
    response_model=ClothingItemResponse,
    status_code=status.HTTP_200_OK,
)
def update_my_closet_item_media(
    payload: ClothingItemMediaUpdate,
    item_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Update the validated image URL and/or AI description on an owned wardrobe item."""
    return update_closet_item_media_controller(db, current_user.id, item_id, payload)


@router.get(
    "/{item_id}/image",
    status_code=status.HTTP_200_OK,
)
def get_my_closet_item_image(
    item_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> Response:
    """Stream the authenticated owner's private clothing item image."""
    image_bytes, media_type = get_closet_item_image_controller(
        db,
        current_user.id,
        item_id,
    )
    return Response(
        content=image_bytes,
        media_type=media_type,
        headers={
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
    )


@router.post(
    "/{item_id}/image",
    response_model=ClothingItemResponse,
    status_code=status.HTTP_200_OK,
)
async def upload_my_closet_item_image(
    request: Request,
    item_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Validate and upload raw image bytes (JPEG/PNG/WebP, <= 5 MB) for a wardrobe item."""
    body = await request.body()
    return upload_closet_item_image_controller(
        db,
        current_user.id,
        item_id,
        data=body,
        content_type=request.headers.get("content-type"),
    )


@router.delete(
    "/{item_id}",
    response_model=ClothingItemResponse,
    status_code=status.HTTP_200_OK,
)
def soft_delete_my_closet_item(
    item_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClothingItemResponse:
    """Soft-delete (deactivate) a wardrobe item owned by the authenticated user."""
    return delete_closet_item_controller(db, current_user.id, item_id)


@router.post(
    "/{item_id}/analyze",
    response_model=ClosetItemVisionAnalyzeResponse,
    status_code=status.HTTP_200_OK,
)
def analyze_my_closet_item_image(
    payload: ClosetItemVisionAnalyzeRequest,
    item_id: int = Path(..., ge=1),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ClosetItemVisionAnalyzeResponse:
    """Analyze an owned garment image via the standalone AI vision service."""
    return analyze_closet_item_vision_controller(db, current_user.id, item_id, payload)
