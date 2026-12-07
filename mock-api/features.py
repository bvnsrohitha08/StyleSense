from __future__ import annotations

from typing import Any, Callable

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, model_validator

from state import MockUser, _utc_iso, mock_state


class _StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class StyleDNAUpdate(_StrictModel):
    user_type: str = Field(default="individual", min_length=1, max_length=60)
    preferred_colors: list[str] = Field(default_factory=list, max_length=25)
    style_description: str = Field(default="", max_length=600)
    aesthetic_ids: list[int] = Field(default_factory=list, max_length=20)


class BrandSelectionUpdate(_StrictModel):
    brand_ids: list[int] = Field(default_factory=list, max_length=50)


class PreferencesUpdate(_StrictModel):
    preferred_fabrics: list[str] = Field(default_factory=list, max_length=30)
    preferred_fit: str | None = Field(default=None, min_length=1, max_length=60)
    comfort_preferences: dict[str, Any] | list[str] = Field(default_factory=dict)
    budget_min: int | None = Field(default=None, ge=0)
    budget_max: int | None = Field(default=None, ge=0)
    currency: str = Field(default="INR", min_length=3, max_length=3)
    brand_ids: list[int] | None = Field(default=None, max_length=50)

    @model_validator(mode="after")
    def validate_budget_and_currency(self) -> "PreferencesUpdate":
        if (
            self.budget_min is not None
            and self.budget_max is not None
            and self.budget_max < self.budget_min
        ):
            raise ValueError("budget_max must be greater than or equal to budget_min")
        self.currency = self.currency.upper()
        return self


class ClosetItemCreate(_StrictModel):
    name: str = Field(..., min_length=1, max_length=120)
    category: str = Field(..., min_length=1, max_length=60)
    color: str = Field(..., min_length=1, max_length=60)
    fabric: str = Field(..., min_length=1, max_length=60)
    brand_id: int | None = Field(default=None, ge=1)
    size: str = Field(default="M", min_length=1, max_length=24)
    image_url: str = Field(
        default="https://mock.stylesense.local/closet/placeholder.svg",
        min_length=1,
        max_length=500,
    )
    tags: list[str] = Field(default_factory=list, max_length=20)


class ClosetItemUpdate(_StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    category: str | None = Field(default=None, min_length=1, max_length=60)
    color: str | None = Field(default=None, min_length=1, max_length=60)
    fabric: str | None = Field(default=None, min_length=1, max_length=60)
    brand_id: int | None = Field(default=None, ge=1)
    size: str | None = Field(default=None, min_length=1, max_length=24)
    image_url: str | None = Field(default=None, min_length=1, max_length=500)
    tags: list[str] | None = Field(default=None, max_length=20)


class OutfitGenerateRequest(_StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    occasion: str = Field(default="casual", min_length=1, max_length=80)
    clothing_item_ids: list[int] | None = Field(default=None, min_length=1, max_length=15)
    max_items: int = Field(default=3, ge=1, le=8)
    is_saved: bool = False


class OutfitUpdateRequest(_StrictModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    occasion: str | None = Field(default=None, min_length=1, max_length=80)
    clothing_item_ids: list[int] | None = Field(default=None, min_length=1, max_length=15)
    is_saved: bool | None = None


class OutfitFeedbackRequest(_StrictModel):
    rating: int = Field(..., ge=1, le=5)
    comments: str = Field(default="", max_length=500)


def _dedupe_clean_strings(values: list[str]) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    for raw in values:
        item = raw.strip()
        key = item.lower()
        if item and key not in seen:
            seen.add(key)
            cleaned.append(item)
    return cleaned


def _dedupe_preserve_order(values: list[int]) -> list[int]:
    seen: set[int] = set()
    result: list[int] = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result


def _validate_catalog_ids(ids: list[int], catalog: dict[int, dict[str, Any]], label: str) -> list[int]:
    deduped = _dedupe_preserve_order(ids)
    missing = [item_id for item_id in deduped if item_id not in catalog]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Unknown {label} id(s): {missing}",
        )
    return deduped


def _get_owned_active_closet_item(user_id: str, item_id: int) -> dict[str, Any]:
    item = mock_state.closet_by_id.get(item_id)
    if not item or item["user_id"] != user_id or not item["is_active"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Closet item not found")
    return item


def _validate_outfit_item_ids(user_id: str, item_ids: list[int]) -> list[int]:
    if len(item_ids) != len(set(item_ids)):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Duplicate clothing_item_ids are not allowed in an outfit",
        )
    for item_id in item_ids:
        item = mock_state.closet_by_id.get(item_id)
        if not item or item["user_id"] != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Clothing item {item_id} not found",
            )
        if not item["is_active"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Clothing item {item_id} is inactive",
            )
    return list(item_ids)


def _format_style_dna(user_id: str) -> dict[str, Any]:
    record = mock_state.style_dna_by_user.setdefault(
        user_id,
        {
            "user_type": "individual",
            "preferred_colors": [],
            "style_description": "",
            "aesthetic_ids": [],
            "updated_at": _utc_iso(),
        },
    )
    aesthetics = [
        mock_state.aesthetics[aid]
        for aid in record["aesthetic_ids"]
        if aid in mock_state.aesthetics
    ]
    return {
        "user_id": user_id,
        "user_type": record["user_type"],
        "preferred_colors": list(record["preferred_colors"]),
        "style_description": record["style_description"],
        "aesthetic_ids": list(record["aesthetic_ids"]),
        "aesthetics": aesthetics,
        "updated_at": record["updated_at"],
    }


def _format_preferences(user_id: str) -> dict[str, Any]:
    record = mock_state.preferences_by_user.setdefault(
        user_id,
        {
            "preferred_fabrics": [],
            "preferred_fit": "regular",
            "comfort_preferences": [],
            "budget_min": 0,
            "budget_max": 0,
            "currency": "INR",
            "brand_ids": [],
            "updated_at": _utc_iso(),
        },
    )
    comfort_val = record["comfort_preferences"]
    comfort_copy: Any = (
        dict(comfort_val) if isinstance(comfort_val, dict) else list(comfort_val)
    )
    brands = [mock_state.brands[bid] for bid in record["brand_ids"] if bid in mock_state.brands]
    return {
        "user_id": user_id,
        "preferred_fabrics": list(record["preferred_fabrics"]),
        "preferred_fit": record["preferred_fit"],
        "comfort_preferences": comfort_copy,
        "budget_min": record["budget_min"],
        "budget_max": record["budget_max"],
        "currency": record["currency"],
        "brand_ids": list(record["brand_ids"]),
        "selected_brands": brands,
        "updated_at": record["updated_at"],
    }


def _format_closet_item(item: dict[str, Any]) -> dict[str, Any]:
    brand = mock_state.brands.get(item["brand_id"]) if item.get("brand_id") else None
    return {
        "id": item["id"],
        "user_id": item["user_id"],
        "name": item["name"],
        "category": item["category"],
        "color": item["color"],
        "fabric": item["fabric"],
        "brand_id": item["brand_id"],
        "brand_name": brand["name"] if brand else None,
        "size": item["size"],
        "image_url": item["image_url"],
        "tags": list(item["tags"]),
        "is_active": item["is_active"],
        "created_at": item["created_at"],
        "updated_at": item["updated_at"],
    }


def _format_outfit(outfit: dict[str, Any]) -> dict[str, Any]:
    items = [
        _format_closet_item(mock_state.closet_by_id[item_id])
        for item_id in outfit["clothing_item_ids"]
        if item_id in mock_state.closet_by_id
    ]
    fb = outfit.get("feedback")
    return {
        "id": outfit["id"],
        "user_id": outfit["user_id"],
        "name": outfit["name"],
        "occasion": outfit["occasion"],
        "clothing_item_ids": list(outfit["clothing_item_ids"]),
        "items": items,
        "ai_reasoning": outfit["ai_reasoning"],
        "is_saved": outfit["is_saved"],
        "is_mock": outfit["is_mock"],
        "source": outfit["source"],
        "feedback": dict(fb) if isinstance(fb, dict) else None,
        "created_at": outfit["created_at"],
        "updated_at": outfit["updated_at"],
    }


def _get_owned_outfit(user_id: str, outfit_id: int) -> dict[str, Any]:
    outfit = mock_state.outfits_by_id.get(outfit_id)
    if not outfit or outfit["user_id"] != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Outfit not found")
    return outfit


def _paginate(items: list[dict[str, Any]], limit: int, offset: int) -> dict[str, Any]:
    total = len(items)
    sliced = items[offset : offset + limit]
    return {"items": sliced, "total": total, "limit": limit, "offset": offset}


def _select_deterministic_items(
    user_id: str,
    occasion: str,
    max_items: int,
) -> tuple[list[int], str]:
    active_items = [
        item
        for item in mock_state.closet_by_id.values()
        if item["user_id"] == user_id and item["is_active"]
    ]
    if not active_items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Add at least one active closet item before generating an outfit",
        )

    style_dna = _format_style_dna(user_id)
    prefs = _format_preferences(user_id)
    preferred_colors = {c.lower() for c in style_dna["preferred_colors"]}
    preferred_fabrics = {f.lower() for f in prefs["preferred_fabrics"]}
    occasion_key = occasion.strip().lower()

    def score_item(item: dict[str, Any]) -> tuple[int, int]:
        score = 0
        if (item.get("color") or "").lower() in preferred_colors:
            score += 3
        if (item.get("fabric") or "").lower() in preferred_fabrics:
            score += 2
        if any(occasion_key in tag.lower() for tag in item.get("tags", [])):
            score += 4
        return (-score, item["id"])

    ranked = sorted(active_items, key=score_item)
    chosen: list[dict[str, Any]] = []
    seen_categories: set[str] = set()
    for item in ranked:
        cat = item["category"].lower()
        if cat not in seen_categories:
            chosen.append(item)
            seen_categories.add(cat)
        if len(chosen) >= max_items:
            break
    for item in ranked:
        if len(chosen) >= max_items:
            break
        if item not in chosen:
            chosen.append(item)

    chosen_ids = [item["id"] for item in chosen]
    reasoning = (
        f"Mock deterministic selection for '{occasion}' prioritizing distinct categories "
        f"({', '.join(item['category'] for item in chosen)}) and matching user colors/fabrics."
    )
    return chosen_ids, reasoning


def create_feature_router(get_current_user: Callable[..., MockUser]) -> APIRouter:
    """Create Phase 4B domain routers bound to the Phase 4A auth dependency."""
    router = APIRouter(prefix="/api")

    @router.get("/aesthetics", tags=["style-dna"])
    def list_aesthetics(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        ordered = [mock_state.aesthetics[aid] for aid in sorted(mock_state.aesthetics)]
        return _paginate(ordered, limit, offset)

    @router.get("/style-dna", tags=["style-dna"])
    def get_style_dna(current_user: MockUser = Depends(get_current_user)) -> dict[str, Any]:
        return _format_style_dna(current_user.id)

    @router.put("/style-dna", tags=["style-dna"])
    def update_style_dna(
        payload: StyleDNAUpdate,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        valid_aids = _validate_catalog_ids(
            payload.aesthetic_ids, mock_state.aesthetics, "aesthetic"
        )
        mock_state.style_dna_by_user[current_user.id] = {
            "user_type": payload.user_type,
            "preferred_colors": _dedupe_clean_strings(payload.preferred_colors),
            "style_description": payload.style_description,
            "aesthetic_ids": valid_aids,
            "updated_at": _utc_iso(),
        }
        return _format_style_dna(current_user.id)

    @router.get("/brands", tags=["preferences"])
    def list_brands(
        search: str | None = Query(default=None, max_length=100),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> dict[str, Any]:
        ordered = [mock_state.brands[bid] for bid in sorted(mock_state.brands)]
        if search:
            term = search.strip().lower()
            ordered = [brand for brand in ordered if term in brand["name"].lower()]
        return _paginate(ordered, limit, offset)

    @router.get("/preferences", tags=["preferences"])
    def get_preferences(current_user: MockUser = Depends(get_current_user)) -> dict[str, Any]:
        return _format_preferences(current_user.id)

    @router.put("/preferences", tags=["preferences"])
    def update_preferences(
        payload: PreferencesUpdate,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        existing = _format_preferences(current_user.id)
        brand_ids = existing["brand_ids"]
        if payload.brand_ids is not None:
            brand_ids = _validate_catalog_ids(payload.brand_ids, mock_state.brands, "brand")

        comfort_copy: Any = (
            dict(payload.comfort_preferences)
            if isinstance(payload.comfort_preferences, dict)
            else _dedupe_clean_strings(payload.comfort_preferences)
        )
        mock_state.preferences_by_user[current_user.id] = {
            "preferred_fabrics": _dedupe_clean_strings(payload.preferred_fabrics),
            "preferred_fit": payload.preferred_fit,
            "comfort_preferences": comfort_copy,
            "budget_min": payload.budget_min,
            "budget_max": payload.budget_max,
            "currency": payload.currency,
            "brand_ids": brand_ids,
            "updated_at": _utc_iso(),
        }
        return _format_preferences(current_user.id)

    @router.put("/preferences/brands", tags=["preferences"])
    def update_preferred_brands(
        payload: BrandSelectionUpdate,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        valid_brand_ids = _validate_catalog_ids(payload.brand_ids, mock_state.brands, "brand")
        existing = mock_state.preferences_by_user.setdefault(
            current_user.id,
            {
                "preferred_fabrics": [],
                "preferred_fit": "regular",
                "comfort_preferences": [],
                "budget_min": 0,
                "budget_max": 0,
                "currency": "INR",
                "brand_ids": [],
                "updated_at": _utc_iso(),
            },
        )
        existing["brand_ids"] = valid_brand_ids
        existing["updated_at"] = _utc_iso()
        return _format_preferences(current_user.id)

    @router.get("/closet", tags=["closet"])
    def list_closet_items(
        category: str | None = Query(default=None, max_length=60),
        color: str | None = Query(default=None, max_length=60),
        fabric: str | None = Query(default=None, max_length=60),
        brand_id: int | None = Query(default=None, ge=1),
        size: str | None = Query(default=None, max_length=24),
        tag: str | None = Query(default=None, max_length=60),
        search: str | None = Query(default=None, max_length=100),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        items = [
            item
            for item in mock_state.closet_by_id.values()
            if item["user_id"] == current_user.id and item["is_active"]
        ]
        items.sort(key=lambda entry: entry["id"])

        if category:
            cat_term = category.strip().lower()
            items = [entry for entry in items if entry["category"].lower() == cat_term]
        if color:
            color_term = color.strip().lower()
            items = [entry for entry in items if (entry.get("color") or "").lower() == color_term]
        if fabric:
            fabric_term = fabric.strip().lower()
            items = [entry for entry in items if (entry.get("fabric") or "").lower() == fabric_term]
        if brand_id is not None:
            items = [entry for entry in items if entry["brand_id"] == brand_id]
        if size:
            size_term = size.strip().lower()
            items = [entry for entry in items if (entry.get("size") or "").lower() == size_term]
        if tag:
            tag_term = tag.strip().lower()
            items = [
                entry for entry in items if any(t.lower() == tag_term for t in entry["tags"])
            ]
        if search:
            q = search.strip().lower()
            items = [
                entry
                for entry in items
                if q in entry["name"].lower()
                or q in entry["category"].lower()
                or q in (entry.get("color") or "").lower()
                or q in (entry.get("fabric") or "").lower()
                or any(q in t.lower() for t in entry["tags"])
            ]

        formatted = [_format_closet_item(entry) for entry in items]
        return _paginate(formatted, limit, offset)

    @router.post("/closet", status_code=status.HTTP_201_CREATED, tags=["closet"])
    def create_closet_item(
        payload: ClosetItemCreate,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        if payload.brand_id is not None and payload.brand_id not in mock_state.brands:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Unknown brand id: {payload.brand_id}",
            )
        now = _utc_iso()
        item_id = mock_state.next_closet_id()
        record = {
            "id": item_id,
            "user_id": current_user.id,
            "name": payload.name,
            "category": payload.category.lower(),
            "color": payload.color.lower(),
            "fabric": payload.fabric.lower(),
            "brand_id": payload.brand_id,
            "size": payload.size,
            "image_url": payload.image_url,
            "tags": _dedupe_clean_strings(payload.tags),
            "is_active": True,
            "created_at": now,
            "updated_at": now,
        }
        mock_state.closet_by_id[item_id] = record
        return _format_closet_item(record)

    @router.get("/closet/{item_id}", tags=["closet"])
    def get_closet_item(
        item_id: int,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        item = _get_owned_active_closet_item(current_user.id, item_id)
        return _format_closet_item(item)

    @router.patch("/closet/{item_id}", tags=["closet"])
    def update_closet_item(
        item_id: int,
        payload: ClosetItemUpdate,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        item = _get_owned_active_closet_item(current_user.id, item_id)
        updates = payload.model_dump(exclude_unset=True)
        if "brand_id" in updates and updates["brand_id"] is not None:
            if updates["brand_id"] not in mock_state.brands:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Unknown brand id: {updates['brand_id']}",
                )
        for field in ("name", "size", "image_url", "brand_id"):
            if field in updates:
                item[field] = updates[field]
        for field in ("category", "color", "fabric"):
            if field in updates and updates[field] is not None:
                item[field] = updates[field].lower()
        if "tags" in updates and updates["tags"] is not None:
            item["tags"] = _dedupe_clean_strings(updates["tags"])
        item["updated_at"] = _utc_iso()
        return _format_closet_item(item)

    @router.delete("/closet/{item_id}", tags=["closet"])
    def delete_closet_item(
        item_id: int,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        item = _get_owned_active_closet_item(current_user.id, item_id)
        item["is_active"] = False
        item["updated_at"] = _utc_iso()
        return {"message": "Closet item deactivated", "id": item_id, "is_active": False}

    @router.get("/outfits", tags=["outfits"])
    def list_outfits(
        saved_only: bool = Query(default=False),
        occasion: str | None = Query(default=None, max_length=80),
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        outfits = [
            outfit
            for outfit in mock_state.outfits_by_id.values()
            if outfit["user_id"] == current_user.id
        ]
        outfits.sort(key=lambda entry: entry["id"])
        if saved_only:
            outfits = [entry for entry in outfits if entry["is_saved"]]
        if occasion:
            occ_term = occasion.strip().lower()
            outfits = [entry for entry in outfits if entry["occasion"].lower() == occ_term]
        formatted = [_format_outfit(entry) for entry in outfits]
        return _paginate(formatted, limit, offset)

    @router.post("/outfits/generate", status_code=status.HTTP_201_CREATED, tags=["outfits"])
    def generate_outfit(
        payload: OutfitGenerateRequest,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        if payload.clothing_item_ids is not None:
            selected_ids = _validate_outfit_item_ids(current_user.id, payload.clothing_item_ids)
            reasoning = (
                f"Mock outfit assembled from validated closet items {selected_ids} "
                f"for '{payload.occasion}'."
            )
        else:
            selected_ids, reasoning = _select_deterministic_items(
                current_user.id, payload.occasion, payload.max_items
            )

        now = _utc_iso()
        outfit_id = mock_state.next_outfit_id()
        record = {
            "id": outfit_id,
            "user_id": current_user.id,
            "name": payload.name or f"{payload.occasion.title()} Mock Look #{outfit_id}",
            "occasion": payload.occasion.lower(),
            "clothing_item_ids": selected_ids,
            "ai_reasoning": reasoning,
            "is_saved": payload.is_saved,
            "is_mock": True,
            "source": "mock-deterministic-engine",
            "feedback": None,
            "created_at": now,
            "updated_at": now,
        }
        mock_state.outfits_by_id[outfit_id] = record
        return _format_outfit(record)

    @router.get("/outfits/{outfit_id}", tags=["outfits"])
    def get_outfit(
        outfit_id: int,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        outfit = _get_owned_outfit(current_user.id, outfit_id)
        return _format_outfit(outfit)

    @router.patch("/outfits/{outfit_id}", tags=["outfits"])
    def update_outfit(
        outfit_id: int,
        payload: OutfitUpdateRequest,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        outfit = _get_owned_outfit(current_user.id, outfit_id)
        updates = payload.model_dump(exclude_unset=True)
        if "clothing_item_ids" in updates and updates["clothing_item_ids"] is not None:
            outfit["clothing_item_ids"] = _validate_outfit_item_ids(
                current_user.id, updates["clothing_item_ids"]
            )
        if "name" in updates and updates["name"] is not None:
            outfit["name"] = updates["name"]
        if "occasion" in updates and updates["occasion"] is not None:
            outfit["occasion"] = updates["occasion"].lower()
        if "is_saved" in updates and updates["is_saved"] is not None:
            outfit["is_saved"] = updates["is_saved"]
        outfit["updated_at"] = _utc_iso()
        return _format_outfit(outfit)

    @router.post("/outfits/{outfit_id}/feedback", tags=["outfits"])
    def submit_outfit_feedback(
        outfit_id: int,
        payload: OutfitFeedbackRequest,
        current_user: MockUser = Depends(get_current_user),
    ) -> dict[str, Any]:
        outfit = _get_owned_outfit(current_user.id, outfit_id)
        now = _utc_iso()
        entry = {
            "rating": payload.rating,
            "comments": payload.comments,
            "updated_at": now,
        }
        outfit["feedback"] = entry
        outfit["updated_at"] = now
        return {"outfit_id": outfit_id, "feedback": entry, "outfit": _format_outfit(outfit)}

    return router
