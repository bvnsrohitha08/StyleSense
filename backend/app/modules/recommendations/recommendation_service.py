"""Rule-based personalized outfit recommendation and feedback business logic."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from itertools import product
import re
from typing import Any

from sqlalchemy.orm import Session

from app.ai.services.context_builder import build_ai_user_context
from app.ai.services.recommendation_persistence import persist_ai_outfit_recommendation
from app.db.exceptions import RecordNotFoundError
from app.modules.closet.models import ClothingItem
from app.modules.closet.repository import list_clothing_items
from app.modules.recommendations.models import Outfit, OutfitFeedback
from app.modules.recommendations.recommendation_validation import (
    RecommendationFeedbackRequest,
    RecommendationGenerateRequest,
    RecommendationUpdateRequest,
)
from app.modules.recommendations.repository import (
    delete_outfit,
    get_outfit_feedback,
    list_outfits,
    require_outfit,
    set_outfit_saved,
    update_outfit,
    upsert_outfit_feedback,
)
from app.services.database_service import transaction_scope

_TOP_KEYWORDS = {
    "top",
    "tops",
    "shirt",
    "t-shirt",
    "tshirt",
    "tee",
    "blouse",
    "kurta",
    "sweater",
    "hoodie",
    "polo",
    "tank",
    "camisole",
    "knit",
}
_BOTTOM_KEYWORDS = {
    "bottom",
    "bottoms",
    "pants",
    "trousers",
    "jeans",
    "skirt",
    "shorts",
    "chinos",
    "leggings",
    "slacks",
    "denim",
}
_ONE_PIECE_KEYWORDS = {
    "dress",
    "dresses",
    "jumpsuit",
    "romper",
    "gown",
    "saree",
    "suit",
    "co-ord",
    "one-piece",
    "one piece",
}
_OUTERWEAR_KEYWORDS = {
    "outerwear",
    "jacket",
    "coat",
    "blazer",
    "cardigan",
    "shrug",
    "vest",
    "trench",
    "overcoat",
}
_FOOTWEAR_KEYWORDS = {
    "footwear",
    "shoe",
    "shoes",
    "sneaker",
    "sneakers",
    "heels",
    "boot",
    "boots",
    "sandal",
    "sandals",
    "loafer",
    "loafers",
    "flats",
}
_ACCESSORY_KEYWORDS = {
    "accessory",
    "accessories",
    "bag",
    "belt",
    "scarf",
    "hat",
    "watch",
    "jewelry",
    "sunglasses",
}

_NEUTRAL_COLORS = {
    "black",
    "white",
    "ivory",
    "cream",
    "off-white",
    "beige",
    "tan",
    "khaki",
    "grey",
    "gray",
    "charcoal",
    "navy",
    "brown",
    "camel",
    "taupe",
    "denim",
    "silver",
    "gold",
}

_WARM_COLORS = {"red", "orange", "yellow", "coral", "rust", "burgundy", "maroon", "mustard", "peach"}
_COOL_COLORS = {"blue", "teal", "emerald", "mint", "purple", "lavender", "turquoise", "cobalt"}

_SUMMER_FABRICS = {"linen", "cotton", "chambray", "rayon", "viscose", "chiffon", "silk", "bamboo"}
_WINTER_FABRICS = {"wool", "cashmere", "fleece", "velvet", "corduroy", "tweed", "flannel", "leather"}

_CASUAL_TERMS = {"casual", "sneakers", "hoodie", "t-shirt", "tee", "jeans", "shorts", "sweatpants", "denim"}
_FORMAL_TERMS = {"formal", "office", "business", "work", "blazer", "trousers", "slacks", "heels", "loafers", "silk", "suit", "gown"}
_ATHLETIC_TERMS = {"gym", "sport", "athletic", "workout", "running", "activewear", "sweatpants", "leggings"}

_FEEDBACK_RATING_MAP = {
    "like": 5,
    "save": 5,
    "dislike": 2,
    "not_interested": 1,
}

_SEASON_PREFIX_RE = re.compile(r"^Season:\s*([^.]+)\.\s*", re.IGNORECASE)


def infer_feedback_type(rating: int, *, is_saved: bool = False) -> str:
    """Map numeric rating and saved status to a semantic feedback label."""
    if is_saved and rating >= 4:
        return "save"
    if rating >= 4:
        return "like"
    if rating == 3:
        return "neutral"
    if rating == 2:
        return "dislike"
    return "not_interested"


def extract_season_from_reasoning(ai_reasoning: str | None) -> str | None:
    """Extract season metadata stored in ``ai_reasoning`` when present."""
    if not ai_reasoning:
        return None
    match = _SEASON_PREFIX_RE.match(ai_reasoning.strip())
    if not match:
        return None
    value = match.group(1).strip()
    return value or None


def strip_season_prefix(ai_reasoning: str | None) -> str | None:
    """Return the human-readable reasoning text without the leading season tag."""
    if not ai_reasoning:
        return None
    return _SEASON_PREFIX_RE.sub("", ai_reasoning.strip()).strip() or ai_reasoning.strip()


def _classify_item_role(item: ClothingItem) -> str:
    tokens = {
        *(item.category or "").lower().split(),
        *(item.subcategory or "").lower().split(),
    }
    full_cat = (item.category or "").strip().lower()
    full_sub = (item.subcategory or "").strip().lower()

    if full_cat in _ONE_PIECE_KEYWORDS or full_sub in _ONE_PIECE_KEYWORDS or (tokens & _ONE_PIECE_KEYWORDS):
        return "one_piece"
    if full_cat in _OUTERWEAR_KEYWORDS or full_sub in _OUTERWEAR_KEYWORDS or (tokens & _OUTERWEAR_KEYWORDS):
        return "outerwear"
    if full_cat in _FOOTWEAR_KEYWORDS or full_sub in _FOOTWEAR_KEYWORDS or (tokens & _FOOTWEAR_KEYWORDS):
        return "footwear"
    if full_cat in _ACCESSORY_KEYWORDS or full_sub in _ACCESSORY_KEYWORDS or (tokens & _ACCESSORY_KEYWORDS):
        return "accessory"
    if full_cat in _BOTTOM_KEYWORDS or full_sub in _BOTTOM_KEYWORDS or (tokens & _BOTTOM_KEYWORDS):
        return "bottom"
    if full_cat in _TOP_KEYWORDS or full_sub in _TOP_KEYWORDS or (tokens & _TOP_KEYWORDS):
        return "top"
    return "other"


def _item_text_tokens(item: ClothingItem) -> set[str]:
    parts = [
        item.name or "",
        item.category or "",
        item.subcategory or "",
        item.color or "",
        item.fabric or "",
        item.ai_description or "",
        *(str(tag) for tag in (item.tags or [])),
    ]
    return set(re.findall(r"[a-z0-9-]+", " ".join(parts).lower()))


def _colors_compatible(colors: list[str]) -> tuple[bool, str | None]:
    non_neutral = [c for c in colors if c and c not in _NEUTRAL_COLORS]
    if not non_neutral:
        return True, "balanced neutral color palette"
    unique_non_neutral = set(non_neutral)
    if len(unique_non_neutral) == 1:
        return True, f"cohesive {next(iter(unique_non_neutral))} focal tone"
    has_warm = any(c in _WARM_COLORS for c in unique_non_neutral)
    has_cool = any(c in _COOL_COLORS for c in unique_non_neutral)
    if has_warm and has_cool and len(unique_non_neutral) >= 3:
        return False, None
    if len(unique_non_neutral) > 2:
        return False, None
    return True, "complementary color pairing"


def _is_item_compatible_with_context(
    item: ClothingItem,
    *,
    occasion: str | None,
    season: str | None,
) -> bool:
    tokens = _item_text_tokens(item)
    fabric = (item.fabric or "").strip().lower()

    if season:
        season_lower = season.strip().lower()
        if season_lower == "summer" and fabric in _WINTER_FABRICS and "summer" not in tokens:
            return False
        if season_lower == "winter" and "summer-only" in tokens:
            return False

    if occasion:
        occ_lower = occasion.strip().lower()
        if occ_lower in {"formal", "office", "business", "work"} and (tokens & _ATHLETIC_TERMS):
            return False
        if occ_lower in {"gym", "workout", "sport"} and (tokens & {"gown", "blazer", "heels", "suit"}):
            return False

    return True


def _build_feedback_trait_weights(recent_feedback: list[dict[str, Any]]) -> dict[str, float]:
    weights: dict[str, float] = defaultdict(float)
    for fb in recent_feedback:
        rating = fb.get("rating")
        if not isinstance(rating, int):
            continue
        delta = 0.0
        if rating >= 4:
            delta = 1.5 if rating == 5 else 1.0
        elif rating <= 2:
            delta = -2.0 if rating == 1 else -1.25
        if delta == 0.0:
            continue
        for char in fb.get("clothing_characteristics") or []:
            for key in ("category", "color", "fabric"):
                val = (char.get(key) or "").strip().lower()
                if val:
                    weights[f"{key}:{val}"] += delta
    return weights


@dataclass
class _ScoredCandidate:
    items: list[ClothingItem]
    score: float
    reasons: list[str]


def _score_candidate(
    items: list[ClothingItem],
    *,
    context: dict[str, Any],
    occasion: str | None,
    season: str | None,
    feedback_weights: dict[str, float],
) -> _ScoredCandidate | None:
    colors = [(item.color or "").strip().lower() for item in items if item.color]
    colors_ok, color_note = _colors_compatible(colors)
    if not colors_ok:
        return None

    score = 1.0 * len(items)
    reasons: list[str] = []
    if color_note:
        reasons.append(color_note)

    preferred_colors = {c.strip().lower() for c in (context.get("preferred_colors") or []) if c}
    prefs = context.get("preferences") or {}
    preferred_fabrics = {f.strip().lower() for f in (prefs.get("preferred_fabrics") or []) if f}
    preferred_fit = (prefs.get("preferred_fit") or "").strip().lower()
    comfort_prefs = prefs.get("comfort_preferences") or {}
    preferred_brand_names = {
        (b.get("name") or "").strip().lower()
        for b in (context.get("preferred_brands") or [])
        if b.get("name")
    }
    aesthetic_names = {
        (a.get("name") or "").strip().lower()
        for a in (context.get("selected_aesthetics") or [])
        if a.get("name")
    }
    style_dna = context.get("style_dna") or {}
    style_dna_terms = set(
        re.findall(
            r"[a-z0-9-]+",
            f"{style_dna.get('user_type') or ''} {style_dna.get('style_description') or ''}".lower(),
        )
    )
    comfort_terms = set(re.findall(r"[a-z0-9-]+", str(comfort_prefs).lower()))
    body_notes = " ".join(
        f"{bp.get('proportion_summary') or ''} {bp.get('analysis_description') or ''}"
        for bp in (context.get("body_proportion_preferences") or [])
    ).lower()
    body_terms = set(re.findall(r"[a-z0-9-]+", body_notes))

    matched_colors: set[str] = set()
    matched_fabrics: set[str] = set()
    matched_occasion = False
    matched_season = False
    matched_aesthetic_or_dna = False
    matched_body_profile = False
    matched_positive_feedback = False

    for item in items:
        tokens = _item_text_tokens(item)
        item_color = (item.color or "").strip().lower()
        item_fabric = (item.fabric or "").strip().lower()
        item_brand = (item.brand.name if item.brand is not None else "").strip().lower()

        if item_color and item_color in preferred_colors:
            score += 2.5
            matched_colors.add(item_color)

        if item_fabric and item_fabric in preferred_fabrics:
            score += 2.0
            matched_fabrics.add(item_fabric)

        if item_brand and item_brand in preferred_brand_names:
            score += 1.0

        if preferred_fit and preferred_fit in tokens:
            score += 1.5

        if aesthetic_names and (tokens & aesthetic_names):
            score += 2.0
            matched_aesthetic_or_dna = True

        if style_dna_terms and (tokens & style_dna_terms):
            score += 1.2
            matched_aesthetic_or_dna = True

        if comfort_terms and (tokens & comfort_terms):
            score += 1.0

        if body_terms and (tokens & body_terms):
            score += 1.2
            matched_body_profile = True

        if occasion:
            occ_lower = occasion.strip().lower()
            if occ_lower in tokens:
                score += 3.0
                matched_occasion = True
            elif occ_lower in {"formal", "office", "work", "business"} and (tokens & _FORMAL_TERMS):
                score += 2.0
                matched_occasion = True
            elif occ_lower == "casual" and (tokens & _CASUAL_TERMS):
                score += 2.0
                matched_occasion = True

        if season:
            season_lower = season.strip().lower()
            if season_lower in tokens:
                score += 2.5
                matched_season = True
            elif season_lower == "summer" and item_fabric in _SUMMER_FABRICS:
                score += 1.5
                matched_season = True
            elif season_lower == "winter" and item_fabric in _WINTER_FABRICS:
                score += 1.5
                matched_season = True

        fb_score = (
            feedback_weights.get(f"category:{(item.category or '').strip().lower()}", 0.0)
            + feedback_weights.get(f"color:{item_color}", 0.0)
            + feedback_weights.get(f"fabric:{item_fabric}", 0.0)
        )
        score += fb_score
        if fb_score > 0:
            matched_positive_feedback = True

    if matched_colors:
        reasons.append(f"matches preferred colors ({', '.join(sorted(matched_colors))})")
    if matched_fabrics:
        reasons.append(f"uses preferred fabrics ({', '.join(sorted(matched_fabrics))})")
    if matched_aesthetic_or_dna:
        reasons.append("aligns with your Style DNA and aesthetics")
    if matched_body_profile:
        reasons.append("considers your confirmed body profile notes")
    if matched_occasion and occasion:
        reasons.append(f"suited for {occasion}")
    if matched_season and season:
        reasons.append(f"appropriate for {season}")
    if matched_positive_feedback:
        reasons.append("prioritized based on your positive past feedback")

    return _ScoredCandidate(items=items, score=score, reasons=reasons)


def _build_candidate_combinations(
    items: list[ClothingItem],
    *,
    occasion: str | None,
    season: str | None,
) -> list[list[ClothingItem]]:
    eligible = [
        item
        for item in items
        if _is_item_compatible_with_context(item, occasion=occasion, season=season)
    ]
    by_role: dict[str, list[ClothingItem]] = defaultdict(list)
    for item in eligible:
        by_role[_classify_item_role(item)].append(item)

    tops = by_role["top"][:12]
    bottoms = by_role["bottom"][:12]
    one_pieces = by_role["one_piece"][:12]
    outerwears = by_role["outerwear"][:6]
    footwears = by_role["footwear"][:6]

    candidates: list[list[ClothingItem]] = []

    for top, bottom in product(tops, bottoms):
        base = [top, bottom]
        candidates.append(base)
        if footwears:
            for shoe in footwears[:2]:
                candidates.append([*base, shoe])
        if outerwears and (
            (season and season.lower() in {"winter", "autumn", "fall"})
            or (occasion and occasion.lower() in {"formal", "office", "work", "business"})
        ):
            for layer in outerwears[:2]:
                candidates.append([*base, layer])

    for piece in one_pieces:
        candidates.append([piece])
        if footwears:
            for shoe in footwears[:2]:
                candidates.append([piece, shoe])
        if outerwears:
            for layer in outerwears[:2]:
                candidates.append([piece, layer])

    return candidates


def _generate_outfit_name(
    items: list[ClothingItem],
    *,
    occasion: str | None,
    season: str | None,
    index: int,
) -> str:
    prefix_parts = [p.title() for p in (season, occasion) if p]
    if prefix_parts:
        base_label = f"{' '.join(prefix_parts)} Look #{index}"
    else:
        primary_color = next((item.color for item in items if item.color), None)
        base_label = f"{primary_color.title()} Curated Look #{index}" if primary_color else f"Curated Outfit #{index}"
    return base_label[:150]


def generate_recommendations(
    db: Session,
    user_id: int,
    payload: RecommendationGenerateRequest,
) -> tuple[list[Outfit], str]:
    """Generate and persist rule-based personalized outfits from the user's wardrobe."""
    wardrobe = list_clothing_items(db, user_id, include_inactive=False, limit=100, offset=0)
    if not wardrobe:
        return [], "Your wardrobe is empty. Add clothing items to generate outfit recommendations."

    context = build_ai_user_context(
        db,
        user_id,
        occasion=payload.occasion,
        wardrobe_limit=100,
        outfit_limit=20,
        feedback_limit=20,
        include_confirmed_body_preferences=True,
        authorized_for_body_analysis=True,
    )
    feedback_weights = _build_feedback_trait_weights(context.get("recent_feedback") or [])

    existing_outfits = list_outfits(db, user_id, limit=100, offset=0)
    existing_signatures = {
        tuple(sorted(oi.clothing_item_id for oi in outfit.outfit_items))
        for outfit in existing_outfits
        if outfit.outfit_items
    }

    raw_candidates = _build_candidate_combinations(
        wardrobe,
        occasion=payload.occasion,
        season=payload.season,
    )
    if not raw_candidates:
        return [], (
            "No compatible outfit combinations could be formed from your current wardrobe "
            "(add complementary tops and bottoms, or a one-piece item)."
        )

    scored: list[_ScoredCandidate] = []
    seen_signatures: set[tuple[int, ...]] = set(existing_signatures)
    for combo in raw_candidates:
        sig = tuple(sorted(item.id for item in combo))
        if sig in seen_signatures:
            continue
        candidate = _score_candidate(
            combo,
            context=context,
            occasion=payload.occasion,
            season=payload.season,
            feedback_weights=feedback_weights,
        )
        if candidate is not None:
            seen_signatures.add(sig)
            scored.append(candidate)

    if not scored:
        return [], "No new non-duplicate compatible outfits found for the requested criteria."

    scored.sort(key=lambda c: (-c.score, -len(c.items), [i.id for i in c.items]))
    selected = scored[: payload.count]

    created: list[Outfit] = []
    for idx, candidate in enumerate(selected, start=1):
        reason_body = (
            "Selected because it features " + "; ".join(candidate.reasons) + "."
            if candidate.reasons
            else "Selected as a compatible combination from your active wardrobe."
        )
        reasoning = f"Season: {payload.season}. {reason_body}" if payload.season else reason_body
        name = _generate_outfit_name(
            candidate.items,
            occasion=payload.occasion,
            season=payload.season,
            index=len(existing_outfits) + idx,
        )
        outfit = persist_ai_outfit_recommendation(
            db,
            user_id,
            name=name,
            occasion=payload.occasion,
            clothing_item_ids=[item.id for item in candidate.items],
            styling_explanation=reasoning,
            is_saved=False,
            auto_commit=True,
        )
        created.append(outfit)

    return created, f"Generated {len(created)} rule-based outfit recommendation(s)."


def list_user_recommendations(
    db: Session,
    user_id: int,
    *,
    saved_only: bool = False,
    occasion: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> list[Outfit]:
    """List outfit recommendations belonging strictly to ``user_id``."""
    return list_outfits(
        db,
        user_id,
        saved_only=saved_only,
        occasion=occasion,
        limit=limit,
        offset=offset,
    )


def get_user_recommendation(db: Session, user_id: int, outfit_id: int) -> Outfit:
    """Retrieve a single recommendation owned by ``user_id``."""
    return require_outfit(db, user_id, outfit_id)


def update_user_recommendation(
    db: Session,
    user_id: int,
    outfit_id: int,
    payload: RecommendationUpdateRequest,
) -> Outfit:
    """Update allowed metadata fields on an owned recommendation."""
    fields = payload.model_fields_set
    with transaction_scope(db):
        outfit = update_outfit(
            db,
            user_id,
            outfit_id,
            name=payload.name if "name" in fields else None,
            occasion=payload.occasion if "occasion" in fields else None,
            is_saved=payload.is_saved if "is_saved" in fields else None,
        )
    return require_outfit(db, user_id, outfit.id)


def delete_user_recommendation(db: Session, user_id: int, outfit_id: int) -> None:
    """Delete an owned recommendation."""
    with transaction_scope(db):
        delete_outfit(db, user_id, outfit_id)


def submit_recommendation_feedback(
    db: Session,
    user_id: int,
    outfit_id: int,
    payload: RecommendationFeedbackRequest,
) -> tuple[OutfitFeedback, bool]:
    """Create or update feedback for an owned recommendation."""
    effective_rating = (
        payload.rating
        if payload.rating is not None
        else _FEEDBACK_RATING_MAP[payload.feedback_type or "like"]
    )
    with transaction_scope(db):
        feedback = upsert_outfit_feedback(
            db,
            user_id,
            outfit_id,
            rating=effective_rating,
            comments=payload.comments,
        )
        if payload.feedback_type == "save":
            outfit = set_outfit_saved(db, user_id, outfit_id, True)
        elif payload.feedback_type == "not_interested":
            outfit = set_outfit_saved(db, user_id, outfit_id, False)
        else:
            outfit = require_outfit(db, user_id, outfit_id)
        is_saved = outfit.is_saved
    db.refresh(feedback)
    return feedback, is_saved


def get_recommendation_feedback(
    db: Session,
    user_id: int,
    outfit_id: int,
) -> tuple[OutfitFeedback, bool]:
    """Retrieve the authenticated user's feedback for an owned recommendation."""
    outfit = require_outfit(db, user_id, outfit_id)
    feedback = get_outfit_feedback(db, user_id, outfit_id)
    if feedback is None:
        raise RecordNotFoundError("Feedback not found for this recommendation.")
    return feedback, outfit.is_saved
