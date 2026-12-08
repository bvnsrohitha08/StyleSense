"""Deterministically rerank model outfit candidates using supplied wardrobe facts."""

from __future__ import annotations

import re

from app.schemas.recommendations import (
    OutfitRecommendationRequest,
    OutfitRecommendationResponse,
    OutfitSuggestion,
    WardrobeItemInput,
)

_TOKEN = re.compile(r"[a-z0-9]+")
_TOP = {"top", "shirt", "tshirt", "tee", "blouse", "sweater", "hoodie", "topwear"}
_BOTTOM = {"bottom", "pants", "trousers", "jeans", "leggings", "skirt", "shorts", "bottomwear"}
_ONE_PIECE = {"dress", "jumpsuit", "romper", "onesie"}
_FOOTWEAR = {"shoe", "shoes", "footwear", "sneaker", "sneakers", "trainer", "trainers", "boot", "boots", "sandal", "sandals"}


def rerank_outfits(
    response: OutfitRecommendationResponse,
    request: OutfitRecommendationRequest,
) -> OutfitRecommendationResponse:
    """Recalculate candidate scores and order from explicit preferences and item data.

    The model's score is retained as a small tie-breaking signal. User preference
    matches and outfit category coverage take priority whenever those facts are
    available in the backend-supplied request.
    """
    items = {item.item_id: item for item in request.wardrobe_items}
    scored: list[tuple[float, int, OutfitSuggestion]] = []
    seen_sets: set[tuple[int, ...]] = set()

    for original_index, outfit in enumerate(response.outfits):
        key = tuple(sorted(outfit.item_ids))
        if key in seen_sets:
            continue
        seen_sets.add(key)

        selected = [items[item_id] for item_id in outfit.item_ids if item_id in items]
        preference_score, has_preferences = _preference_score(request, selected)
        structure_score, has_structure = _structure_score(request, selected)
        score = _combined_score(
            outfit.compatibility_score,
            preference_score,
            has_preferences,
            structure_score,
            has_structure,
        )

        caveats = list(outfit.caveats)
        if has_preferences and preference_score < 1.0:
            caveat = (
                "The supplied item details do not confirm every listed style, color, "
                "or fabric preference."
            )
            if caveat not in caveats and len(caveats) < 5:
                caveats.append(caveat)
        scored.append((score, original_index, outfit.model_copy(update={"compatibility_score": score, "caveats": caveats})))

    ranked = [entry[2] for entry in sorted(scored, key=lambda entry: (-entry[0], entry[1]))]
    return response.model_copy(update={"outfits": ranked})


def _preference_score(
    request: OutfitRecommendationRequest,
    selected: list[WardrobeItemInput],
) -> tuple[float, bool]:
    checks: list[tuple[str, list[str]]] = []
    for preference in request.style_preferences:
        checks.append((preference, [tag for item in selected for tag in item.tags]))
    for preference in request.preferred_colors:
        checks.append((preference, [item.color for item in selected if item.color]))
    for preference in request.preferred_fabrics:
        checks.append((preference, [item.fabric for item in selected if item.fabric]))

    if not checks:
        return 0.0, False
    matches = sum(any(_matches(preference, value) for value in values) for preference, values in checks)
    return matches / len(checks), True


def _structure_score(
    request: OutfitRecommendationRequest,
    selected: list[WardrobeItemInput],
) -> tuple[float, bool]:
    available = {_category_family(item.category) for item in request.wardrobe_items}
    chosen = {_category_family(item.category) for item in selected}
    has_upper_lower_option = _TOP_FAMILY in available and _BOTTOM_FAMILY in available
    has_one_piece_option = _ONE_PIECE_FAMILY in available
    has_footwear_option = _FOOTWEAR_FAMILY in available

    primary_scores: list[float] = []
    if has_upper_lower_option:
        primary_scores.append(float(_TOP_FAMILY in chosen and _BOTTOM_FAMILY in chosen))
    if has_one_piece_option:
        primary_scores.append(float(_ONE_PIECE_FAMILY in chosen))
    if not primary_scores:
        return 0.0, False

    components: list[tuple[float, float]] = []
    if primary_scores:
        components.append((sum(primary_scores) / len(primary_scores), 0.8))
    if has_footwear_option:
        components.append((float(_FOOTWEAR_FAMILY in chosen), 0.2))
    weight_total = sum(weight for _, weight in components)
    return sum(value * weight for value, weight in components) / weight_total, True


def _combined_score(
    model_score: float,
    preference_score: float,
    has_preferences: bool,
    structure_score: float,
    has_structure: bool,
) -> float:
    components: list[tuple[float, float]] = []
    if has_preferences:
        components.append((preference_score, 0.65 if has_structure else 0.8))
    if has_structure:
        components.append((structure_score, 0.25 if has_preferences else 0.7))
    components.append((model_score, 0.1 if has_preferences and has_structure else 0.2 if has_preferences else 0.3 if has_structure else 1.0))
    total = sum(weight for _, weight in components)
    return round(sum(score * weight for score, weight in components) / total, 3)


def _matches(preference: str, candidate: str) -> bool:
    expected = set(_TOKEN.findall(preference.lower()))
    actual = set(_TOKEN.findall(candidate.lower()))
    return bool(expected and actual and (expected <= actual or actual <= expected))


_TOP_FAMILY = "top"
_BOTTOM_FAMILY = "bottom"
_ONE_PIECE_FAMILY = "one_piece"
_FOOTWEAR_FAMILY = "footwear"


def _category_family(category: str) -> str | None:
    tokens = set(_TOKEN.findall(category.lower()))
    if tokens & _TOP:
        return _TOP_FAMILY
    if tokens & _BOTTOM:
        return _BOTTOM_FAMILY
    if tokens & _ONE_PIECE:
        return _ONE_PIECE_FAMILY
    if tokens & _FOOTWEAR:
        return _FOOTWEAR_FAMILY
    return None
