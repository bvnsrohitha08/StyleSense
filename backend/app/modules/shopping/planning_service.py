"""Phase 19.3 intelligent wardrobe gap, outfit completion, budget, duplicate, and capsule planner."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any, Literal

from fastapi import status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.ai.services.context_builder import build_ai_user_context
from app.db.exceptions import OwnershipViolationError, RecordNotFoundError
from app.modules.closet.models import ClothingItem
from app.modules.recommendations.models import Outfit, OutfitItem
from app.modules.shopping.merchant_providers import (
    MerchantSearchLink,
    build_merchant_links_for_keywords,
    list_supported_merchant_providers,
    sanitize_search_keywords,
)
from app.modules.shopping.shopping_service import (
    _CATEGORY_SYNONYMS,
    _SHOPPING_CATEGORIES,
    _extract_comfort_constraints,
)
from app.modules.shopping.shopping_validation import ConceptPriority, ShoppingPlanRequest
from app.services.ai_client_service import (
    AIProviderError,
    AIProviderTimeoutError,
    AIServiceClientProtocol,
    get_ai_service_client,
)
from app.utils.api_error import APIError

_NEUTRAL_COLORS = {"black", "white", "ivory", "cream", "off white", "beige", "navy", "grey", "gray", "charcoal", "tan", "brown"}
_SEASON_WORDS = {"summer", "winter", "monsoon", "spring", "autumn", "fall", "all-season", "all season"}
_OCCASION_WORDS = {"casual", "work", "office", "formal", "smart casual", "festive", "wedding", "party", "travel", "weekend", "gym"}

_CATEGORY_BUDGET_WEIGHTS: dict[str, int] = {
    "outerwear": 14,
    "footwear": 13,
    "ethnic": 13,
    "bottom": 11,
    "top": 9,
    "activewear": 10,
    "accessory": 6,
}
_PRIORITY_WEIGHTS: dict[ConceptPriority, int] = {
    "high": 3,
    "medium": 2,
    "low": 1,
}

_FALLBACK_CONCEPT_BLUEPRINTS: dict[str, tuple[str, str, str]] = {
    "outerwear": (
        "Lightweight Neutral Layering Jacket",
        "lightweight breathable cotton layering jacket",
        "Layers cleanly over your existing tops and bottoms for instant outfit depth.",
    ),
    "bottom": (
        "Tailored Straight Everyday Trousers",
        "tailored regular fit cotton chinos",
        "Pairs cleanly across casual and work tops to multiply daily combinations.",
    ),
    "footwear": (
        "Versatile Minimalist Loafers or Sneakers",
        "minimalist clean everyday sneakers loafers",
        "Grounds casual and smart-casual outfits comfortably without clashing.",
    ),
    "top": (
        "Breathable Textured Everyday Shirt",
        "breathable cotton linen regular fit shirt",
        "Refreshes upper-body rotation and mixes naturally with saved bottoms.",
    ),
    "accessory": (
        "Minimalist Woven Belt or Accent Scarf",
        "classic minimalist leather belt woven scarf",
        "Adds subtle finishing polish across existing festive and work outfits.",
    ),
    "ethnic": (
        "Breathable Cotton Handloom Kurta",
        "handloom cotton straight kurta",
        "Supports festive and cultural occasions alongside neutral bottoms.",
    ),
    "activewear": (
        "Moisture-Wicking Stretch Active Layer",
        "breathable stretch cotton athleisure top joggers",
        "Adds comfortable movement-ready pieces aligned with everyday active routines.",
    ),
}


@dataclass(frozen=True, slots=True)
class AnalyzedGap:
    category: str
    owned_count: int
    priority: ConceptPriority
    reason: str


@dataclass(frozen=True, slots=True)
class WardrobeAnalysis:
    total_active_items: int
    category_counts: dict[str, int]
    items_by_category: dict[str, list[ClothingItem]]
    top_colors: list[str]
    seasons_detected: list[str]
    occasions_detected: list[str]
    data_sufficiency: Literal["empty", "limited", "moderate", "rich"]
    sufficiency_note: str
    identified_gaps: list[AnalyzedGap]


@dataclass(slots=True)
class PlannedConceptData:
    concept_id: str
    title: str
    category: str
    priority: ConceptPriority
    reason: str
    versatility_note: str | None
    suggested_colors: list[str]
    occasions: list[str]
    compatible_item_ids: list[int]
    compatible_garments: list[ClothingItem]
    estimated_new_outfits: int
    duplicate_warning: str | None
    allocated_budget: int | None
    suggested_budget_min: int | None
    suggested_budget_max: int | None
    budget_currency: str
    search_keywords: str
    suggestion_label: Literal["AI Wardrobe Concept", "Rule-Based Wardrobe Concept"]
    merchant_links: list[MerchantSearchLink]


@dataclass(frozen=True, slots=True)
class ShoppingPlanResult:
    mode: str
    summary: str
    generation_mode: Literal["ai", "rule_based", "rule_based_fallback"]
    model: str | None
    fallback_reason: str | None
    sources: list[dict[str, Any]]
    wardrobe_stats: WardrobeAnalysis
    selected_anchor_garments: list[ClothingItem]
    has_budget: bool
    total_budget: int | None
    total_allocated: int | None
    remaining_budget: int | None
    currency: str
    budget_note: str
    concepts: list[PlannedConceptData]
    supported_platforms: list[dict[str, Any]]
    message: str


def _canonical_category(raw_category: str | None, raw_sub: str | None = None) -> str:
    cat = (raw_category or "").strip().lower()
    sub = (raw_sub or "").strip().lower()
    for canonical, aliases in _CATEGORY_SYNONYMS.items():
        if cat in aliases or sub in aliases or canonical in cat:
            return canonical
    return "top"


def analyze_wardrobe(
    owned_items: list[ClothingItem],
    *,
    style_preferences: list[str],
    occasion: str | None = None,
) -> WardrobeAnalysis:
    """Inspect real owned garments without assuming missing categories are mandatory purchases."""
    category_counts: dict[str, int] = {cat: 0 for cat in _SHOPPING_CATEGORIES}
    items_by_category: dict[str, list[ClothingItem]] = {cat: [] for cat in _SHOPPING_CATEGORIES}
    color_counter: Counter[str] = Counter()
    seasons: list[str] = []
    occasions: list[str] = []

    for item in owned_items:
        bucket = _canonical_category(item.category, item.subcategory)
        category_counts[bucket] += 1
        items_by_category[bucket].append(item)
        if item.color and item.color.strip():
            color_counter[item.color.strip().title()] += 1
        combined_tags = " ".join(
            [str(t) for t in (item.tags or [])] + [item.ai_description or "", item.name]
        ).lower()
        for season in sorted(_SEASON_WORDS):
            if season in combined_tags and season.title() not in seasons:
                seasons.append(season.title())
        for occ in sorted(_OCCASION_WORDS):
            if occ in combined_tags and occ.title() not in occasions:
                occasions.append(occ.title())

    total = len(owned_items)
    if total == 0:
        sufficiency: Literal["empty", "limited", "moderate", "rich"] = "empty"
        note = "Your closet has 0 active garments; guidance starts from your Style DNA and preferences. Add pieces in Closet for garment-matched planning."
    elif total <= 3:
        sufficiency = "limited"
        note = f"Based on {total} closet item(s) plus saved Style DNA; add more garments to unlock fuller capsule and combination counts."
    elif total <= 9:
        sufficiency = "moderate"
        note = f"Based on {total} closet items across {sum(1 for c in category_counts.values() if c > 0)} categories."
    else:
        sufficiency = "rich"
        note = f"Rich wardrobe context ({total} active items) enabling cross-garment gap, duplicate, and capsule pairing checks."

    gaps: list[AnalyzedGap] = []
    tops = category_counts["top"]
    bottoms = category_counts["bottom"]
    outerwear = category_counts["outerwear"]
    footwear = category_counts["footwear"]
    ethnic = category_counts["ethnic"]
    accessory = category_counts["accessory"]

    # Evidence-grounded gaps only (avoid assuming absent category == mandatory purchase)
    if tops >= 2 and bottoms == 0:
        gaps.append(
            AnalyzedGap(
                category="bottom",
                owned_count=0,
                priority="high",
                reason=f"You own {tops} top(s) with no active bottomwear yet; a versatile trouser/jean creates immediate full outfits.",
            )
        )
    elif bottoms >= 2 and tops == 0:
        gaps.append(
            AnalyzedGap(
                category="top",
                owned_count=0,
                priority="high",
                reason=f"You own {bottoms} bottomwear piece(s) and 0 tops; adding breathable tops turns them into wearable daily outfits.",
            )
        )

    if (tops >= 2 or bottoms >= 2) and outerwear == 0:
        gaps.append(
            AnalyzedGap(
                category="outerwear",
                owned_count=0,
                priority="high",
                reason=f"You own {tops} top(s) and {bottoms} bottom(s) without layering outerwear; one structured jacket multiplies outfit range.",
            )
        )

    if (tops + bottoms >= 2) and footwear == 0:
        gaps.append(
            AnalyzedGap(
                category="footwear",
                owned_count=0,
                priority="medium",
                reason=f"Your closet holds {tops + bottoms} everyday apparel item(s) with 0 footwear pairings recorded.",
            )
        )

    has_festive_context = ethnic > 0 or (occasion and any(w in occasion.lower() for w in ("festive", "wedding", "ethnic")))
    if has_festive_context and accessory == 0:
        gaps.append(
            AnalyzedGap(
                category="accessory",
                owned_count=0,
                priority="medium",
                reason="You have festive/ethnic styling context without finishing accessories logged to elevate those looks.",
            )
        )

    if total > 0 and not gaps and outerwear <= 1 and (tops + bottoms >= 3):
        gaps.append(
            AnalyzedGap(
                category="accessory",
                owned_count=accessory,
                priority="low",
                reason="Core categories are already represented; subtle accessories offer low-redundancy versatility.",
            )
        )

    if total == 0:
        style_hint = f" ({', '.join(style_preferences[:2])})" if style_preferences else ""
        gaps.extend(
            [
                AnalyzedGap("top", 0, "high", f"Starter breathable top aligned with your saved Style DNA{style_hint}."),
                AnalyzedGap("bottom", 0, "high", "Versatile neutral bottomwear to pair with starter tops."),
                AnalyzedGap("footwear", 0, "medium", "Everyday comfort footwear matching your preferred routine."),
            ]
        )

    return WardrobeAnalysis(
        total_active_items=total,
        category_counts=category_counts,
        items_by_category=items_by_category,
        top_colors=[c for c, _ in color_counter.most_common(5)],
        seasons_detected=seasons[:6],
        occasions_detected=occasions[:6],
        data_sufficiency=sufficiency,
        sufficiency_note=note,
        identified_gaps=gaps[:5],
    )


def _colors_compatible(c1: str | None, c2: str | None) -> bool:
    if not c1 or not c2:
        return True
    l1 = c1.strip().lower()
    l2 = c2.strip().lower()
    if l1 in _NEUTRAL_COLORS or l2 in _NEUTRAL_COLORS:
        return True
    return l1 != l2


def _detect_duplicate_overlap(
    category: str,
    suggested_colors: list[str],
    title: str,
    owned_items: list[ClothingItem],
) -> tuple[ClothingItem | None, str | None]:
    """Identify potential garment overlap from category, color, subcategory, and keywords."""
    norm_cat = _canonical_category(category)
    color_set = {c.strip().lower() for c in suggested_colors if c.strip()}
    title_words = {w.strip(" ,.-").lower() for w in title.split() if len(w.strip(" ,.-")) >= 4}

    for item in owned_items:
        item_cat = _canonical_category(item.category, item.subcategory)
        if item_cat != norm_cat:
            continue
        item_color = (item.color or "").strip().lower()
        item_words = {
            w.strip(" ,.-").lower()
            for w in f"{item.name} {item.subcategory or ''}".split()
            if len(w.strip(" ,.-")) >= 4
        }
        same_color = bool(item_color and any(c in item_color or item_color in c for c in color_set))
        shared_tokens = title_words & item_words
        if same_color or len(shared_tokens) >= 2:
            color_desc = f"{item.color} " if item.color else ""
            return (
                item,
                (
                    f"Similar item in your closet: '{item.name}' ({color_desc}{item.category}). "
                    "Priority lowered based on saved metadata; consider a distinct colour or silhouette."
                ),
            )
    return None, None


def _compute_compatible_garments_and_pairings(
    *,
    category: str,
    suggested_colors: list[str],
    owned_items: list[ClothingItem],
    anchor_items: list[ClothingItem],
    preferred_ids: list[int] | None = None,
) -> tuple[list[ClothingItem], int]:
    """Compute validated owned compatible garments and deterministic new outfit combinations."""
    if not owned_items:
        return [], 0

    norm_cat = _canonical_category(category)
    owned_by_id = {item.id: item for item in owned_items}
    anchor_ids = {item.id for item in anchor_items}
    target_color = suggested_colors[0] if suggested_colors else None

    if anchor_items:
        # In Shop the Outfit mode, prioritize selected anchors + compatible cross-category pieces
        matched: list[ClothingItem] = []
        for a in anchor_items:
            if _canonical_category(a.category, a.subcategory) != norm_cat:
                matched.append(a)
        for cid in (preferred_ids or []):
            item = owned_by_id.get(cid)
            if item is not None and item not in matched and _canonical_category(item.category, item.subcategory) != norm_cat:
                matched.append(item)
        if not matched:
            matched = list(anchor_items[:3])
        return matched[:4], 1 if any(item.id in anchor_ids for item in matched) else 0

    tops = [i for i in owned_items if _canonical_category(i.category, i.subcategory) == "top" and _colors_compatible(target_color, i.color)]
    bottoms = [i for i in owned_items if _canonical_category(i.category, i.subcategory) == "bottom" and _colors_compatible(target_color, i.color)]
    outerwears = [i for i in owned_items if _canonical_category(i.category, i.subcategory) == "outerwear" and _colors_compatible(target_color, i.color)]
    ethnics = [i for i in owned_items if _canonical_category(i.category, i.subcategory) == "ethnic" and _colors_compatible(target_color, i.color)]

    if norm_cat == "top":
        partners = bottoms or outerwears
        new_outfits = len(bottoms) if bottoms else len(outerwears)
    elif norm_cat == "bottom":
        partners = tops or outerwears
        new_outfits = len(tops) if tops else len(outerwears)
    elif norm_cat in {"outerwear", "footwear"}:
        if tops and bottoms:
            partners = tops[:2] + bottoms[:2]
            new_outfits = min(len(tops) * len(bottoms), 25)
        else:
            partners = tops or bottoms or ethnics
            new_outfits = len(partners)
    elif norm_cat == "accessory":
        partners = ethnics or (tops[:2] + bottoms[:2])
        new_outfits = len(ethnics) if ethnics else (min(len(tops) * len(bottoms), 16) if tops and bottoms else len(partners))
    else:
        partners = [i for i in owned_items if _canonical_category(i.category, i.subcategory) != norm_cat]
        new_outfits = len(partners)

    # Preserve AI-selected valid compatible IDs at the front if they belong to partner categories
    ordered: list[ClothingItem] = []
    seen: set[int] = set()
    for cid in (preferred_ids or []):
        item = owned_by_id.get(cid)
        if item is not None and _canonical_category(item.category, item.subcategory) != norm_cat and item.id not in seen:
            seen.add(item.id)
            ordered.append(item)
    for item in partners:
        if item.id not in seen:
            seen.add(item.id)
            ordered.append(item)
    return ordered[:4], max(0, int(new_outfits))


def allocate_smart_budget(
    concepts: list[PlannedConceptData],
    total_budget_minor: int | None,
    currency: str,
) -> tuple[int | None, int | None]:
    """Deterministically allocate INR minor-unit budget without ever exceeding total_budget."""
    if total_budget_minor is None or total_budget_minor <= 0 or not concepts:
        for c in concepts:
            c.allocated_budget = None
            c.suggested_budget_min = None
            c.suggested_budget_max = None
            c.budget_currency = currency
        return (0 if total_budget_minor == 0 else None), total_budget_minor

    weights: list[int] = []
    for c in concepts:
        cat_w = _CATEGORY_BUDGET_WEIGHTS.get(c.category, 10)
        pri_w = _PRIORITY_WEIGHTS.get(c.priority, 2)
        weights.append(cat_w * pri_w)

    total_weight = sum(weights) or len(concepts)
    unit_step = 10000 if currency == "INR" and total_budget_minor >= 100000 else 100

    allocations: list[int] = []
    running_sum = 0
    for idx, w in enumerate(weights):
        raw_share = (total_budget_minor * w) // total_weight
        # Floor to clean ₹100 / ₹1 steps so sum never exceeds total_budget_minor
        stepped = (raw_share // unit_step) * unit_step
        if idx == len(weights) - 1:
            remaining_cap = total_budget_minor - running_sum
            stepped = min(stepped, remaining_cap)
        allocations.append(max(0, stepped))
        running_sum += max(0, stepped)

    # Distribute leftover steps safely by priority/weight while respecting total_budget_minor
    leftover = total_budget_minor - running_sum
    priority_order = sorted(range(len(concepts)), key=lambda i: (-weights[i], i))
    while leftover >= unit_step:
        added_any = False
        for idx in priority_order:
            if leftover < unit_step:
                break
            allocations[idx] += unit_step
            leftover -= unit_step
            running_sum += unit_step
            added_any = True
        if not added_any:
            break

    for c, alloc in zip(concepts, allocations):
        c.allocated_budget = alloc
        c.budget_currency = currency
        if alloc > 0:
            low = ((int(alloc * 0.75)) // 100) * 100
            c.suggested_budget_min = max(100, low) if alloc >= 100 else alloc
            c.suggested_budget_max = alloc
        else:
            c.suggested_budget_min = None
            c.suggested_budget_max = None

    remaining = total_budget_minor - running_sum
    return running_sum, remaining


def _lower_priority(priority: ConceptPriority) -> ConceptPriority:
    if priority == "high":
        return "medium"
    return "low"


def _build_rule_based_concepts(
    *,
    payload: ShoppingPlanRequest,
    analysis: WardrobeAnalysis,
    owned_items: list[ClothingItem],
    anchor_items: list[ClothingItem],
    style_preferences: list[str],
    preferred_colors: list[str],
    preferred_fabrics: list[str],
    comfort_constraints: list[str],
) -> tuple[str, list[PlannedConceptData]]:
    """Deterministic fallback generator grounded strictly in owned items & profile."""
    anchor_categories = {_canonical_category(a.category, a.subcategory) for a in anchor_items}
    target_cats: list[tuple[str, ConceptPriority, str]] = []

    if payload.mode == "shop_the_outfit" and anchor_items:
        # Suggest complementary categories missing from the selected anchor outfit
        for candidate_cat in ("bottom", "top", "outerwear", "footwear", "accessory"):
            if candidate_cat not in anchor_categories:
                anchor_names = ", ".join(a.name for a in anchor_items[:2])
                target_cats.append(
                    (
                        candidate_cat,
                        "high" if len(target_cats) < 2 else "medium",
                        f"Completes your selected piece(s) ({anchor_names}) for {payload.occasion or 'everyday'} wear.",
                    )
                )
    else:
        for gap in analysis.identified_gaps:
            target_cats.append((gap.category, gap.priority, gap.reason))
        for fallback_cat in ("outerwear", "bottom", "footwear", "top", "accessory"):
            if all(cat != fallback_cat for cat, _, _ in target_cats):
                _, _, default_reason = _FALLBACK_CONCEPT_BLUEPRINTS[fallback_cat]
                target_cats.append((fallback_cat, "low", default_reason))

    chosen_colors = [c for c in preferred_colors if c] or (
        [c for c in analysis.top_colors if c] if analysis.top_colors else ["Navy", "Olive", "Beige"]
    )
    aes_hint = style_preferences[0] if style_preferences else ""
    fabric_hint = preferred_fabrics[0] if preferred_fabrics else ""
    comfort_hint = f" ({comfort_constraints[0]})" if comfort_constraints else ""
    occ_list = [payload.occasion] if payload.occasion else (analysis.occasions_detected[:2] or ["Everyday", "Smart Casual"])

    concepts: list[PlannedConceptData] = []
    for idx, (cat, pri, base_reason) in enumerate(target_cats[: payload.max_concepts], start=1):
        base_title, base_kw, _ = _FALLBACK_CONCEPT_BLUEPRINTS[cat]
        color_choice = chosen_colors[(idx - 1) % len(chosen_colors)]
        title = " ".join(p for p in (aes_hint, color_choice, base_title) if p)[:150] or base_title
        kw = " ".join(
            p
            for p in (
                aes_hint,
                color_choice,
                fabric_hint if cat in {"top", "bottom", "ethnic"} else "",
                base_kw,
                payload.occasion or "",
            )
            if p
        )
        safe_kw = sanitize_search_keywords(kw)
        compat_items, new_outfits = _compute_compatible_garments_and_pairings(
            category=cat,
            suggested_colors=[color_choice],
            owned_items=owned_items,
            anchor_items=anchor_items,
        )
        dup_item, dup_warning = _detect_duplicate_overlap(cat, [color_choice], title, owned_items)
        final_priority = _lower_priority(pri) if dup_item is not None else pri

        versatility_note = (
            f"Combines across {new_outfits} validated pairing(s) with your existing closet pieces."
            if new_outfits > 0
            else (
                "Starter building block aligned with your saved Style DNA."
                if analysis.total_active_items == 0
                else "Designed for cross-occasion wear alongside neutral wardrobe staples."
            )
        )

        concepts.append(
            PlannedConceptData(
                concept_id=f"rule-{payload.mode}-{cat}-{idx}",
                title=title,
                category=cat,
                priority=final_priority,
                reason=f"{base_reason}{comfort_hint}",
                versatility_note=versatility_note,
                suggested_colors=[color_choice],
                occasions=occ_list[:2],
                compatible_item_ids=[i.id for i in compat_items],
                compatible_garments=compat_items,
                estimated_new_outfits=new_outfits,
                duplicate_warning=dup_warning,
                allocated_budget=None,
                suggested_budget_min=None,
                suggested_budget_max=None,
                budget_currency=payload.currency,
                search_keywords=safe_kw,
                suggestion_label="Rule-Based Wardrobe Concept",
                merchant_links=[],
            )
        )

    if analysis.total_active_items == 0:
        summary = "Your closet is empty, so these starter concepts are tailored from your Style DNA and saved preferences. Add garments to Closet for exact pairing counts."
    elif anchor_items:
        summary = f"Complementary pieces selected to complete your {len(anchor_items)} chosen wardrobe piece(s) without duplicating what you already own."
    else:
        summary = f"Prioritized shopping concepts built from your {analysis.total_active_items} active garment(s), wardrobe gaps, and duplicate checks."
    return summary, concepts


def plan_shopping_for_user(
    db: Session,
    user_id: int,
    payload: ShoppingPlanRequest,
    *,
    ai_client: AIServiceClientProtocol | None = None,
) -> ShoppingPlanResult:
    """Execute Wardrobe Gap Analysis, Shop the Outfit, Smart Budget, Duplicate Prevention & Capsule guidance."""
    # Load full active ClothingItem ORM objects scoped strictly to user_id (needed for images/compatibility)
    owned_items = list(
        db.scalars(
            select(ClothingItem)
            .where(ClothingItem.user_id == user_id, ClothingItem.is_active.is_(True))
            .order_by(ClothingItem.id.asc())
        ).all()
    )
    owned_by_id = {item.id: item for item in owned_items}

    # Resolve outfit_id or selected_clothing_item_ids with strict user ownership verification
    anchor_items: list[ClothingItem] = []
    seen_anchor_ids: set[int] = set()

    if payload.outfit_id is not None:
        outfit = db.scalars(
            select(Outfit)
            .options(selectinload(Outfit.outfit_items))
            .where(Outfit.id == payload.outfit_id)
        ).first()
        if outfit is None:
            raise RecordNotFoundError("Selected outfit was not found.")
        if outfit.user_id != user_id:
            raise OwnershipViolationError("You do not own the selected outfit.")
        for oi in outfit.outfit_items:
            item = owned_by_id.get(oi.clothing_item_id)
            if item is not None and item.id not in seen_anchor_ids:
                seen_anchor_ids.add(item.id)
                anchor_items.append(item)

    for cid in payload.selected_clothing_item_ids:
        item = owned_by_id.get(cid)
        if item is None:
            exists_other = db.get(ClothingItem, cid)
            if exists_other is not None:
                raise OwnershipViolationError("One or more selected closet items belong to another user.")
            raise RecordNotFoundError("Selected closet garment was not found.")
        if item.id not in seen_anchor_ids:
            seen_anchor_ids.add(item.id)
            anchor_items.append(item)

    context = build_ai_user_context(db, user_id, occasion=payload.occasion, wardrobe_limit=40)
    preferences_dict = context.get("preferences") or {}
    style_preferences = [
        str(a.get("name"))
        for a in (context.get("selected_aesthetics") or [])
        if isinstance(a, dict) and a.get("name")
    ]
    preferred_brands = [
        str(b.get("name"))
        for b in (context.get("preferred_brands") or [])
        if isinstance(b, dict) and b.get("name")
    ]
    preferred_colors = [str(c) for c in (context.get("preferred_colors") or []) if c]
    preferred_fabrics = [str(f) for f in (preferences_dict.get("preferred_fabrics") or []) if f]
    comfort_constraints = _extract_comfort_constraints(preferences_dict)

    effective_budget = (
        payload.total_budget
        if payload.total_budget is not None
        else preferences_dict.get("budget_max")
    )
    effective_currency = (
        payload.currency
        if payload.total_budget is not None
        else str(preferences_dict.get("currency") or "INR").upper()
    )

    analysis = analyze_wardrobe(
        owned_items,
        style_preferences=style_preferences,
        occasion=payload.occasion,
    )

    def _to_ai_garment(item: ClothingItem) -> dict[str, Any]:
        return {
            "item_id": item.id,
            "name": item.name,
            "category": item.category,
            "color": item.color,
            "fabric": item.fabric,
            "tags": list(item.tags or []),
        }

    client = ai_client or get_ai_service_client()
    fallback_reason: str | None = None
    ai_sources: list[dict[str, Any]] = []
    ai_model: str | None = None
    concepts: list[PlannedConceptData] = []
    summary = ""

    if not payload.use_ai:
        mode: Literal["ai", "rule_based", "rule_based_fallback"] = "rule_based"
    elif not client.is_configured():
        if not payload.allow_fallback:
            raise APIError(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="AI shopping planning service is not configured.",
                error_code="ai_service_not_configured",
            )
        fallback_reason = "AI shopping planning service is not configured."
        mode = "rule_based_fallback"
    else:
        try:
            ai_res = client.plan_shopping(
                mode=payload.mode,
                occasion=payload.occasion,
                wardrobe_items=[_to_ai_garment(i) for i in owned_items[:50]],
                anchor_items=[_to_ai_garment(a) for a in anchor_items[:12]],
                style_preferences=style_preferences,
                preferred_brands=preferred_brands,
                preferred_colors=preferred_colors,
                preferred_fabrics=preferred_fabrics,
                comfort_constraints=comfort_constraints,
                budget_total=effective_budget,
                budget_currency=effective_currency,
                verified_context={
                    "category_counts": analysis.category_counts,
                    "top_colors": analysis.top_colors,
                    "data_sufficiency": analysis.data_sufficiency,
                    "gaps": [
                        {"category": g.category, "priority": g.priority, "reason": g.reason}
                        for g in analysis.identified_gaps
                    ],
                },
                max_concepts=payload.max_concepts,
            )
            seen_titles: set[str] = set()
            for idx, item in enumerate(ai_res.concepts[: payload.max_concepts], start=1):
                title_norm = item.title.strip().lower()
                if title_norm in seen_titles:
                    continue
                seen_titles.add(title_norm)
                safe_kw = sanitize_search_keywords(item.search_keywords)
                pri: ConceptPriority = (
                    item.priority if item.priority in ("high", "medium", "low") else "medium"  # type: ignore[assignment]
                )
                dup_item, dup_warning = _detect_duplicate_overlap(
                    item.category,
                    item.suggested_colors,
                    item.title,
                    owned_items,
                )
                if dup_item is not None:
                    pri = _lower_priority(pri)

                compat_items, new_outfits = _compute_compatible_garments_and_pairings(
                    category=item.category,
                    suggested_colors=item.suggested_colors,
                    owned_items=owned_items,
                    anchor_items=anchor_items,
                    preferred_ids=item.compatible_item_ids,
                )
                concepts.append(
                    PlannedConceptData(
                        concept_id=f"ai-{payload.mode}-{item.category}-{idx}",
                        title=item.title,
                        category=item.category,
                        priority=pri,
                        reason=item.styling_rationale,
                        versatility_note=item.versatility_note,
                        suggested_colors=list(item.suggested_colors),
                        occasions=list(item.occasions),
                        compatible_item_ids=[g.id for g in compat_items],
                        compatible_garments=compat_items,
                        estimated_new_outfits=new_outfits,
                        duplicate_warning=dup_warning,
                        allocated_budget=None,
                        suggested_budget_min=None,
                        suggested_budget_max=None,
                        budget_currency=effective_currency,
                        search_keywords=safe_kw,
                        suggestion_label="AI Wardrobe Concept",
                        merchant_links=[],
                    )
                )
            if concepts:
                mode = "ai"
                summary = ai_res.summary
                ai_model = ai_res.model
                ai_sources = list(ai_res.sources)
            else:
                fallback_reason = "AI returned no usable wardrobe concepts."
                mode = "rule_based_fallback"
        except AIProviderTimeoutError as exc:
            if not payload.allow_fallback:
                raise APIError(
                    status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                    detail="AI shopping planning request timed out.",
                    error_code="ai_service_timeout",
                ) from exc
            fallback_reason = "AI shopping planning timed out."
            mode = "rule_based_fallback"
        except (AIProviderError, ValueError) as exc:
            if not payload.allow_fallback:
                raise APIError(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI shopping planning service is temporarily unavailable.",
                    error_code="ai_service_unavailable",
                ) from exc
            fallback_reason = str(exc)
            mode = "rule_based_fallback"

    if not concepts:
        summary, concepts = _build_rule_based_concepts(
            payload=payload,
            analysis=analysis,
            owned_items=owned_items,
            anchor_items=anchor_items,
            style_preferences=style_preferences,
            preferred_colors=preferred_colors,
            preferred_fabrics=preferred_fabrics,
            comfort_constraints=comfort_constraints,
        )

    total_allocated, remaining_budget = allocate_smart_budget(
        concepts,
        effective_budget,
        effective_currency,
    )
    for concept in concepts:
        concept.merchant_links = build_merchant_links_for_keywords(
            concept.search_keywords,
            platform=payload.platform,
            budget_min_minor=concept.suggested_budget_min,
            budget_max_minor=concept.suggested_budget_max,
            currency=effective_currency,
        )

    budget_note = (
        "Suggested budget allocations are planning estimates only — check each store for current prices."
        if effective_budget is not None
        else "No shopping budget was supplied; provide an INR budget to enable smart budget allocation."
    )

    return ShoppingPlanResult(
        mode=payload.mode,
        summary=summary,
        generation_mode=mode,
        model=ai_model,
        fallback_reason=fallback_reason if mode == "rule_based_fallback" else None,
        sources=ai_sources,
        wardrobe_stats=analysis,
        selected_anchor_garments=anchor_items,
        has_budget=effective_budget is not None,
        total_budget=effective_budget,
        total_allocated=total_allocated,
        remaining_budget=remaining_budget,
        currency=effective_currency,
        budget_note=budget_note,
        concepts=concepts,
        supported_platforms=list_supported_merchant_providers(),
        message=f"Generated {len(concepts)} personalized wardrobe concept(s).",
    )
