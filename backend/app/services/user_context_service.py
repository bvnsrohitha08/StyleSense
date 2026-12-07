"""User context aggregation service for AI recommendation and assistant pipelines."""

from __future__ import annotations

from collections import Counter
from typing import Any

from sqlalchemy.orm import Session

from app.db.exceptions import normalize_pagination
from app.modules.auth.repository import require_user_by_id
from app.modules.closet.repository import (
    count_active_clothing_items,
    list_clothing_items,
)
from app.modules.preferences.repository import get_preferences, list_user_brands
from app.modules.recommendations.repository import (
    list_outfits,
    list_recent_outfit_feedback,
)
from app.modules.style_dna.repository import (
    get_style_dna,
    list_body_analyses,
    list_user_aesthetics,
)


def get_user_context(
    db: Session,
    user_id: int,
    *,
    wardrobe_limit: int = 30,
    outfit_limit: int = 10,
    feedback_limit: int = 10,
    include_confirmed_body_preferences: bool = False,
    authorized_for_body_analysis: bool = False,
) -> dict[str, Any]:
    """Build a bounded, JSON-serializable, privacy-safe context snapshot for ``user_id``.

    Excludes password hashes, tokens, API keys, private photo URLs, and other
    users' records. Confirmed body proportion preferences are included only when
    both ``include_confirmed_body_preferences`` and ``authorized_for_body_analysis``
    are explicitly ``True``.
    """
    user = require_user_by_id(db, user_id)
    bounded_wardrobe_limit, _ = normalize_pagination(wardrobe_limit, 0)
    bounded_outfit_limit, _ = normalize_pagination(outfit_limit, 0)
    bounded_feedback_limit, _ = normalize_pagination(feedback_limit, 0)

    style_dna = get_style_dna(db, user_id)
    aesthetics = list_user_aesthetics(db, user_id)
    brands = list_user_brands(db, user_id)
    preferences = get_preferences(db, user_id)

    active_item_count = count_active_clothing_items(db, user_id)
    wardrobe_items = list_clothing_items(
        db,
        user_id,
        include_inactive=False,
        limit=bounded_wardrobe_limit,
        offset=0,
    )
    saved_outfits = list_outfits(
        db,
        user_id,
        saved_only=True,
        limit=bounded_outfit_limit,
        offset=0,
    )
    recent_feedback = list_recent_outfit_feedback(
        db,
        user_id,
        limit=bounded_feedback_limit,
        offset=0,
    )

    category_counts = Counter(item.category for item in wardrobe_items)

    context: dict[str, Any] = {
        "user": {
            "id": user.id,
            "name": user.name,
            "is_active": user.is_active,
        },
        "style_dna": (
            {
                "user_type": style_dna.user_type,
                "preferred_colors": list(style_dna.preferred_colors or []),
                "style_description": style_dna.style_description,
            }
            if style_dna is not None
            else None
        ),
        "selected_aesthetics": [
            {"id": aesthetic.id, "name": aesthetic.name} for aesthetic in aesthetics
        ],
        "preferred_colors": (
            list(style_dna.preferred_colors or []) if style_dna is not None else []
        ),
        "preferred_brands": [{"id": brand.id, "name": brand.name} for brand in brands],
        "preferences": {
            "preferred_fabrics": (
                list(preferences.preferred_fabrics or []) if preferences is not None else []
            ),
            "preferred_fit": preferences.preferred_fit if preferences is not None else None,
            "comfort_preferences": (
                dict(preferences.comfort_preferences or {}) if preferences is not None else {}
            ),
            "budget_min": preferences.budget_min if preferences is not None else None,
            "budget_max": preferences.budget_max if preferences is not None else None,
            "currency": preferences.currency if preferences is not None else "INR",
        },
        "wardrobe_summary": {
            "active_item_count": active_item_count,
            "categories": dict(sorted(category_counts.items())),
            "items": [
                {
                    "id": item.id,
                    "name": item.name,
                    "category": item.category,
                    "subcategory": item.subcategory,
                    "color": item.color,
                    "fabric": item.fabric,
                    "brand": item.brand.name if item.brand is not None else None,
                    "size": item.size,
                    "tags": list(item.tags or []),
                }
                for item in wardrobe_items
            ],
        },
        "saved_outfits": [
            {
                "id": outfit.id,
                "name": outfit.name,
                "occasion": outfit.occasion,
                "ai_reasoning": outfit.ai_reasoning,
                "item_ids": [oi.clothing_item_id for oi in outfit.outfit_items],
            }
            for outfit in saved_outfits
        ],
        "recent_feedback": [
            {
                "outfit_id": fb.outfit_id,
                "rating": fb.rating,
                "comments": fb.comments,
                "created_at": fb.created_at.isoformat() if fb.created_at else None,
            }
            for fb in recent_feedback
        ],
    }

    if include_confirmed_body_preferences and authorized_for_body_analysis:
        confirmed_analyses = list_body_analyses(
            db,
            user_id,
            confirmed_only=True,
            limit=5,
            offset=0,
        )
        context["body_proportion_preferences"] = [
            {
                "id": analysis.id,
                "proportion_summary": analysis.proportion_summary,
                "analysis_description": analysis.analysis_description,
            }
            for analysis in confirmed_analyses
        ]

    return context
