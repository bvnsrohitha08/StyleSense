"""Run live GPT-OSS and optional Qwen checks and save outputs for human review."""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from app.config import AI_SERVICE_ROOT, GROQ_API_KEY, VISION_MAX_IMAGE_BYTES
from app.schemas.chat import FashionChatRequest
from app.services.fashion_chat_service import generate_fashion_reply
from app.schemas.recommendations import OutfitRecommendationRequest
from app.services.outfit_recommendation_service import recommend_outfits
from app.services.vision_service import analyze_image
from app.utils.image_input import validate_image_reference

CASES_PATH = AI_SERVICE_ROOT / "data" / "evaluation" / "assistant_quality_cases.json"
VISION_CASES_PATH = AI_SERVICE_ROOT / "data" / "evaluation" / "vision_image_cases.json"
REAL_VISION_CASES_PATH = AI_SERVICE_ROOT / "data" / "evaluation" / "real_vision_cases.json"
OUTFIT_CASE_PATH = AI_SERVICE_ROOT / "data" / "evaluation" / "outfit_recommendation_case.json"
RESULTS_DIR = AI_SERVICE_ROOT / "data" / "evaluation" / "results"


def _image_data_url(path: Path) -> str:
    payload = path.read_bytes()
    if not payload or len(payload) > VISION_MAX_IMAGE_BYTES:
        raise ValueError(f"Image must be between 1 byte and {VISION_MAX_IMAGE_BYTES} bytes")
    media_type, _ = mimetypes.guess_type(path.name)
    if media_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise ValueError("Image extension must identify JPEG, PNG, or WebP")
    reference = f"data:{media_type};base64,{base64.b64encode(payload).decode('ascii')}"
    return validate_image_reference(reference)


def _run_text_case(case: dict) -> dict:
    metrics: dict[str, int | float | None] = {}
    request = FashionChatRequest(message=case["message"], user_context=case.get("user_context", {}))
    started = perf_counter()
    reply, model, sources = generate_fashion_reply(request, metrics_callback=metrics.update)
    lowered_reply = reply.casefold()
    automatic_flags = [
        phrase
        for phrase in case.get("watch_phrases", [])
        if phrase.casefold() in lowered_reply
    ]
    return {
        "id": case["id"],
        "model": model,
        "response": reply,
        "sources": sources,
        "end_to_end_seconds": round(perf_counter() - started, 4),
        "provider_metrics": metrics,
        "review_criteria": case["review_criteria"],
        "automatic_flags": automatic_flags,
        "human_review": "pending",
    }


def _find_vision_case(image_path: Path) -> dict | None:
    for manifest_path in (VISION_CASES_PATH, REAL_VISION_CASES_PATH):
        manifest_cases = json.loads(manifest_path.read_text(encoding="utf-8"))["cases"]
        expected_case = next(
            (item for item in manifest_cases if Path(item["image_file"]).name == image_path.name),
            None,
        )
        if expected_case:
            split = expected_case.get("split", "synthetic_smoke" if manifest_path == VISION_CASES_PATH else "custom")
            return {**expected_case, "split": split}
    return None


def _run_vision_case(image_path: Path) -> dict:
    expected_case = _find_vision_case(image_path)
    metrics: dict[str, int | float | None] = {}
    started = perf_counter()
    response = analyze_image(
        "Describe visible clothing and accessories. Identify colors and patterns; list uncertain details.",
        _image_data_url(image_path),
        metrics_callback=metrics.update,
    )
    response_items = [item.model_dump() for item in response.items]
    return {
        "id": expected_case["id"] if expected_case else image_path.name,
        "model": response.model,
        "response": {
            "description": response.description,
            "items": response_items,
            "uncertainties": response.uncertainties,
        },
        "benchmark_split": expected_case.get("split", "custom") if expected_case else "custom",
        "expected_visible_items": expected_case["expected_visible_items"] if expected_case else None,
        "synthetic_label_matches": (
            _score_visible_items(expected_case["expected_visible_items"], response_items)
            if expected_case and expected_case["split"] == "synthetic_smoke"
            else None
        ),
        "real_photo_label_matches": (
            _score_visible_items(expected_case["expected_visible_items"], response_items)
            if expected_case and expected_case["split"] == "real_photo_sanity"
            else None
        ),
        "end_to_end_seconds": round(perf_counter() - started, 4),
        "provider_metrics": metrics,
        "human_review": "pending; compare with visible evidence and do not infer personal attributes",
    }


def _run_outfit_case() -> dict:
    case = json.loads(OUTFIT_CASE_PATH.read_text(encoding="utf-8"))
    request = OutfitRecommendationRequest.model_validate(case["request"])
    allowed_ids = {item.item_id for item in request.wardrobe_items}
    metrics: dict[str, int | float | None] = {}
    started = perf_counter()
    response = recommend_outfits(request, metrics_callback=metrics.update)
    serialized = response.model_dump()
    returned_ids = [item_id for outfit in serialized["outfits"] for item_id in outfit["item_ids"]]
    combined_rationale = " ".join(outfit["rationale"] for outfit in serialized["outfits"]).casefold()
    automatic_flags = [
        phrase
        for phrase in case.get("watch_phrases", [])
        if phrase.casefold() in combined_rationale
    ]
    return {
        "id": case["id"],
        "model": response.model,
        "outfits": serialized["outfits"],
        "sources": serialized["sources"],
        "wardrobe_item_ids": sorted(allowed_ids),
        "returned_ids_are_authorized": set(returned_ids).issubset(allowed_ids),
        "automatic_flags": automatic_flags,
        "all_returned_ids": returned_ids,
        "review_criteria": case["review_criteria"],
        "end_to_end_seconds": round(perf_counter() - started, 4),
        "provider_metrics": metrics,
        "human_review": "pending",
    }


def _normalize_label(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def _score_visible_items(expected: list[dict], predicted: list[dict]) -> dict[str, int | float]:
    """Report alias-based category/color matches as a small-set sanity check."""
    used_predictions: set[int] = set()
    category_matches = 0
    color_matches = 0
    joint_matches = 0
    for target in expected:
        target_categories = {
            _normalize_label(value)
            for value in [target["category"], *target.get("category_aliases", [])]
        }
        target_colors = {
            _normalize_label(value)
            for value in [target["visible_color"], *target.get("color_aliases", [])]
        }
        matched_index = None
        has_category = has_color = False
        for index, item in enumerate(predicted):
            if index in used_predictions:
                continue
            category = _normalize_label(item.get("category", ""))
            color = _normalize_label(item.get("visible_color", ""))
            category_ok = any(alias in category or category in alias for alias in target_categories)
            color_ok = any(alias in color or color in alias for alias in target_colors)
            if category_ok:
                has_category = True
            if color_ok:
                has_color = True
            if category_ok and color_ok:
                matched_index = index
                break
        category_matches += int(has_category)
        color_matches += int(has_color)
        if matched_index is not None:
            joint_matches += 1
            used_predictions.add(matched_index)
    expected_count = len(expected)
    return {
        "expected_item_count": expected_count,
        "predicted_item_count": len(predicted),
        "category_matches": category_matches,
        "color_matches": color_matches,
        "joint_item_matches": joint_matches,
        "extra_prediction_count": max(0, len(predicted) - joint_matches),
        "joint_match_rate": round(joint_matches / expected_count, 3) if expected_count else 0.0,
        "scope": "alias-based sanity metric for this small labeled set; not general accuracy",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--image",
        type=Path,
        action="append",
        help="optional consented or checked-in JPEG/PNG/WebP image for Qwen (repeat for multiple images)",
    )
    parser.add_argument("--vision-only", action="store_true", help="skip the text cases and only evaluate supplied images")
    parser.add_argument(
        "--vision-set",
        choices=("real", "synthetic"),
        help="run every image in a checked-in vision set; implies --vision-only",
    )
    parser.add_argument("--outfit-only", action="store_true", help="run only the structured wardrobe recommendation case")
    args = parser.parse_args()
    if not GROQ_API_KEY:
        print("GROQ_API_KEY is not configured. Set it in ai-service/.env locally; do not pass it on the command line.", file=sys.stderr)
        return 2
    if args.image and any(not image.expanduser().is_file() for image in args.image):
        parser.error("each --image must refer to an existing local image file")
    if args.vision_set and args.image:
        parser.error("--vision-set cannot be combined with --image")
    if args.vision_only and not args.image and not args.vision_set:
        parser.error("--vision-only requires --image or --vision-set")

    if (args.vision_only or args.vision_set) and args.outfit_only:
        parser.error("vision-only mode and --outfit-only cannot be combined")
    vision_only = args.vision_only or args.vision_set is not None
    cases = [] if vision_only or args.outfit_only else json.loads(CASES_PATH.read_text(encoding="utf-8"))["cases"]
    text_results: list[dict] = []
    failed = False
    for case in cases:
        try:
            result = _run_text_case(case)
        except Exception as exc:
            result = {"id": case["id"], "error_type": type(exc).__name__, "human_review": "failed live call"}
            failed = True
        text_results.append(result)
        print(f"text {case['id']}: {'ok' if 'response' in result else result['error_type']}")

    vision_results: list[dict] = []
    vision_images = args.image or []
    if args.vision_set:
        manifest_path = REAL_VISION_CASES_PATH if args.vision_set == "real" else VISION_CASES_PATH
        cases_path = json.loads(manifest_path.read_text(encoding="utf-8"))["cases"]
        vision_images = [AI_SERVICE_ROOT / "data" / "evaluation" / "images" / item["image_file"] for item in cases_path]
    for image in vision_images:
        try:
            result = _run_vision_case(image.expanduser().resolve())
            print(f"vision {result['id']}: ok; human review pending")
        except Exception as exc:
            result = {"image_file": image.name, "error_type": type(exc).__name__, "human_review": "failed live call"}
            failed = True
            print(f"vision {image.name}: {type(exc).__name__}")
        vision_results.append(result)

    outfit_results: list[dict] = []
    if not vision_only:
        try:
            result = _run_outfit_case()
            if not result["returned_ids_are_authorized"]:
                raise ValueError("recommendation returned a wardrobe ID outside the supplied set")
            print(f"outfit {result['id']}: ok; human review pending")
        except Exception as exc:
            result = {"id": "wardrobe-outfit-recommendation", "error_type": type(exc).__name__, "human_review": "failed live call"}
            failed = True
            print(f"outfit recommendation: {type(exc).__name__}")
        outfit_results.append(result)

    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "text_cases": text_results,
        "vision_cases": vision_results,
        "outfit_recommendation_cases": outfit_results,
        "review_status": "pending human review; no automatic quality score is assigned",
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    output = RESULTS_DIR / f"live-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Local report: {output}")
    print("Review every answer with data/evaluation/human_review_rubric.md before claiming quality is verified.")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
