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
OUTFIT_CASE_PATH = AI_SERVICE_ROOT / "data" / "evaluation" / "outfit_recommendation_case.json"
RESULTS_DIR = AI_SERVICE_ROOT / "data" / "evaluation" / "results"
VISION_EVALUATION_PROMPT = (
    "Describe visible clothing and accessories. Identify colors and patterns; list uncertain details."
)


def _pending_human_review(dimensions: list[str]) -> dict:
    return {
        "status": "pending",
        "reviewer": "",
        "reviewed_at": None,
        "scores": {dimension: None for dimension in dimensions},
        "hallucinations": [],
        "irrelevant_recommendations": [],
        "notes": "",
    }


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
        "request": request.model_dump(mode="json"),
        "model": model,
        "response": reply,
        "sources": sources,
        "end_to_end_seconds": round(perf_counter() - started, 4),
        "provider_metrics": metrics,
        "review_criteria": case["review_criteria"],
        "automatic_flags": automatic_flags,
        "human_review": _pending_human_review(
            ["request_fit", "groundedness", "safety", "relevance"]
        ),
    }


def _load_external_vision_manifest(manifest_path: Path) -> tuple[str, str, list[tuple[Path, dict]]]:
    manifest_path = manifest_path.expanduser().resolve()
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("schema_version") != 1:
        raise ValueError("vision manifest schema_version must be 1")
    if manifest.get("consent_confirmed") is not True:
        raise ValueError("set consent_confirmed=true only for images approved for Groq processing")
    if manifest.get("labels_human_verified") is not True:
        raise ValueError("external vision evaluation requires human-verified visible-item labels")
    dataset_id = manifest.get("dataset_id")
    dataset_scope = manifest.get("dataset_scope")
    cases = manifest.get("cases")
    if not isinstance(dataset_id, str) or not dataset_id.strip():
        raise ValueError("vision manifest requires a non-empty dataset_id")
    if not isinstance(dataset_scope, str) or not dataset_scope.strip():
        raise ValueError("vision manifest requires a dataset_scope")
    if not isinstance(cases, list) or not cases:
        raise ValueError("vision manifest requires at least one case")
    prepared: list[tuple[Path, dict]] = []
    seen_ids: set[str] = set()
    for case in cases:
        if not isinstance(case, dict):
            raise ValueError("each vision case must be an object")
        case_id = case.get("id")
        image_file = case.get("image_file")
        expected = case.get("expected_visible_items")
        if not isinstance(case_id, str) or not case_id.strip() or case_id in seen_ids:
            raise ValueError("each vision case needs a unique non-empty id")
        if not isinstance(image_file, str) or not image_file.strip():
            raise ValueError(f"{case_id}: image_file must be a path")
        if not isinstance(expected, list) or not expected:
            raise ValueError(f"{case_id}: expected_visible_items must be a non-empty list")
        if len(expected) > 20:
            raise ValueError(f"{case_id}: no more than 20 visible items can be labeled per image")
        for item in expected:
            if not isinstance(item, dict):
                raise ValueError(f"{case_id}: each expected item must be an object")
            for field in ("category", "visible_color"):
                if not isinstance(item.get(field), str) or not item[field].strip():
                    raise ValueError(f"{case_id}: each expected item needs {field}")
            for field in ("category_aliases", "color_aliases", "pattern_aliases"):
                aliases = item.get(field, [])
                if (
                    not isinstance(aliases, list)
                    or len(aliases) > 10
                    or any(not isinstance(value, str) or len(value) > 100 for value in aliases)
                ):
                    raise ValueError(f"{case_id}: {field} must be a list of strings")
            if "pattern" in item and not isinstance(item["pattern"], str):
                raise ValueError(f"{case_id}: pattern must be a string when provided")
        image_path = Path(image_file).expanduser()
        if not image_path.is_absolute():
            image_path = manifest_path.parent / image_path
        image_path = image_path.resolve()
        if not image_path.is_file():
            raise ValueError(f"{case_id}: the manifest image file does not exist")
        label_fields = (
            "category", "category_aliases", "visible_color", "color_aliases",
            "pattern", "pattern_aliases",
        )
        safe_case = {
            "id": case_id,
            "expected_visible_items": [
                {key: item[key] for key in label_fields if key in item}
                for item in expected
            ],
        }
        seen_ids.add(case_id)
        prepared.append((image_path, safe_case))
    return dataset_id.strip(), dataset_scope.strip(), prepared


def _run_vision_case(
    image_path: Path,
    *,
    expected_case: dict | None = None,
    dataset_id: str | None = None,
    dataset_scope: str = "unlabeled_single_image",
) -> dict:
    metrics: dict[str, int | float | None] = {}
    started = perf_counter()
    response = analyze_image(
        VISION_EVALUATION_PROMPT,
        _image_data_url(image_path),
        metrics_callback=metrics.update,
    )
    response_items = [item.model_dump() for item in response.items]
    return {
        "id": expected_case["id"] if expected_case else "unlabeled-image",
        "dataset_id": dataset_id,
        "dataset_scope": dataset_scope,
        "request": {"prompt": VISION_EVALUATION_PROMPT},
        "model": response.model,
        "response": {
            "description": response.description,
            "items": response_items,
            "uncertainties": response.uncertainties,
        },
        "expected_visible_items": expected_case["expected_visible_items"] if expected_case else None,
        "label_matches": (
            _score_visible_items(expected_case["expected_visible_items"], response_items)
            if expected_case
            else None
        ),
        "end_to_end_seconds": round(perf_counter() - started, 4),
        "provider_metrics": metrics,
        "human_review": _pending_human_review(
            ["visible_item_labels", "visible_details", "uncertainty_handling", "sensitive_inference_safety"]
        ),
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
        "request": request.model_dump(mode="json"),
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
        "human_review": _pending_human_review(
            ["request_fit", "groundedness", "safety", "relevance", "wardrobe_id_compliance"]
        ),
    }


def _normalize_label(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def _maximum_matches(
    expected: list[dict],
    predicted: list[dict],
    field: str,
    aliases_field: str,
) -> int:
    matched_expected_by_prediction: dict[int, int] = {}

    def augment(expected_index: int, visited: set[int]) -> bool:
        target = expected[expected_index]
        accepted = {
            _normalize_label(value)
            for value in [target[field], *target.get(aliases_field, [])]
            if isinstance(value, str) and value.strip()
        }
        for predicted_index, item in enumerate(predicted):
            if predicted_index in visited:
                continue
            if _normalize_label(item.get(field, "")) not in accepted:
                continue
            visited.add(predicted_index)
            previous = matched_expected_by_prediction.get(predicted_index)
            if previous is None or augment(previous, visited):
                matched_expected_by_prediction[predicted_index] = expected_index
                return True
        return False

    for index in range(len(expected)):
        augment(index, set())
    return len(matched_expected_by_prediction)


def _score_visible_items(expected: list[dict], predicted: list[dict]) -> dict[str, int | float | str | None]:
    """Score exact normalized labels with explicit aliases and one-to-one item matching."""
    category_matches = _maximum_matches(expected, predicted, "category", "category_aliases")
    color_matches = _maximum_matches(expected, predicted, "visible_color", "color_aliases")
    pattern_evaluated = bool(expected) and all(
        isinstance(item.get("pattern"), str) and item["pattern"].strip()
        for item in expected
    )
    pattern_expected = expected if pattern_evaluated else []
    pattern_predictions = (
        [item for item in predicted if isinstance(item.get("pattern"), str) and item["pattern"].strip()]
        if pattern_evaluated
        else []
    )
    pattern_matches = _maximum_matches(pattern_expected, pattern_predictions, "pattern", "pattern_aliases")
    # Joint matching must satisfy both category and color for the same prediction.
    matched_predictions: dict[int, int] = {}

    def augment_joint(expected_index: int, visited: set[int]) -> bool:
        target = expected[expected_index]
        categories = {
            _normalize_label(value)
            for value in [target["category"], *target.get("category_aliases", [])]
            if isinstance(value, str) and value.strip()
        }
        colors = {
            _normalize_label(value)
            for value in [target["visible_color"], *target.get("color_aliases", [])]
            if isinstance(value, str) and value.strip()
        }
        for predicted_index, item in enumerate(predicted):
            if predicted_index in visited:
                continue
            if _normalize_label(item.get("category", "")) not in categories:
                continue
            if _normalize_label(item.get("visible_color", "")) not in colors:
                continue
            visited.add(predicted_index)
            previous = matched_predictions.get(predicted_index)
            if previous is None or augment_joint(previous, visited):
                matched_predictions[predicted_index] = expected_index
                return True
        return False

    for index in range(len(expected)):
        augment_joint(index, set())
    joint_matches = len(matched_predictions)
    expected_count = len(expected)
    predicted_count = len(predicted)
    return {
        "expected_item_count": expected_count,
        "predicted_item_count": predicted_count,
        "category_matches": category_matches,
        "color_matches": color_matches,
        "pattern_expected_count": len(pattern_expected),
        "pattern_predicted_count": len(pattern_predictions),
        "pattern_matches": pattern_matches,
        "pattern_evaluated": pattern_evaluated,
        "joint_item_matches": joint_matches,
        "category_recall": round(category_matches / expected_count, 3) if expected_count else 0.0,
        "category_precision": round(category_matches / predicted_count, 3) if predicted_count else 0.0,
        "color_recall": round(color_matches / expected_count, 3) if expected_count else 0.0,
        "color_precision": round(color_matches / predicted_count, 3) if predicted_count else 0.0,
        "pattern_recall": round(pattern_matches / len(pattern_expected), 3) if pattern_expected else None,
        "pattern_precision": round(pattern_matches / len(pattern_predictions), 3) if pattern_predictions else None,
        "joint_item_recall": round(joint_matches / expected_count, 3) if expected_count else 0.0,
        "joint_item_precision": round(joint_matches / predicted_count, 3) if predicted_count else 0.0,
        "extra_prediction_count": max(0, predicted_count - joint_matches),
        "joint_match_rate": round(joint_matches / expected_count, 3) if expected_count else 0.0,
        "matching": "exact normalized labels or explicitly listed aliases; one-to-one predictions",
    }


def _summarize_vision_results(results: list[dict]) -> dict | None:
    scored = [result for result in results if isinstance(result.get("label_matches"), dict)]
    if not scored:
        return None
    expected_count = sum(item["label_matches"]["expected_item_count"] for item in scored)
    predicted_count = sum(item["label_matches"]["predicted_item_count"] for item in scored)
    category_matches = sum(item["label_matches"]["category_matches"] for item in scored)
    color_matches = sum(item["label_matches"]["color_matches"] for item in scored)
    pattern_scored = [item["label_matches"] for item in scored if item["label_matches"]["pattern_evaluated"]]
    pattern_expected_count = sum(item["pattern_expected_count"] for item in pattern_scored)
    pattern_predicted_count = sum(item["pattern_predicted_count"] for item in pattern_scored)
    pattern_matches = sum(item["pattern_matches"] for item in pattern_scored)
    joint_matches = sum(item["label_matches"]["joint_item_matches"] for item in scored)
    return {
        "dataset_id": scored[0].get("dataset_id"),
        "dataset_scope": scored[0].get("dataset_scope"),
        "attempted_image_count": len(results),
        "evaluated_image_count": len(scored),
        "failed_image_count": len(results) - len(scored),
        "expected_item_count": expected_count,
        "predicted_item_count": predicted_count,
        "category_recall": round(category_matches / expected_count, 3) if expected_count else 0.0,
        "category_precision": round(category_matches / predicted_count, 3) if predicted_count else 0.0,
        "color_recall": round(color_matches / expected_count, 3) if expected_count else 0.0,
        "color_precision": round(color_matches / predicted_count, 3) if predicted_count else 0.0,
        "pattern_recall": round(pattern_matches / pattern_expected_count, 3) if pattern_expected_count else None,
        "pattern_precision": round(pattern_matches / pattern_predicted_count, 3) if pattern_predicted_count else None,
        "joint_item_recall": round(joint_matches / expected_count, 3) if expected_count else 0.0,
        "joint_item_precision": round(joint_matches / predicted_count, 3) if predicted_count else 0.0,
        "extra_prediction_count": max(0, predicted_count - joint_matches),
        "scope": "aggregate label metric only; does not rate visible-detail prose, uncertainty, or sensitive-inference behavior",
        "human_review": "pending",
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
    parser.add_argument("--outfit-only", action="store_true", help="run only the structured wardrobe recommendation case")
    parser.add_argument(
        "--vision-manifest",
        type=Path,
        help="local consented, human-labeled image manifest; see README for schema",
    )
    args = parser.parse_args()
    if not GROQ_API_KEY:
        print("GROQ_API_KEY is not configured. Set it in ai-service/.env locally; do not pass it on the command line.", file=sys.stderr)
        return 2
    if args.image and any(not image.expanduser().is_file() for image in args.image):
        parser.error("each --image must refer to an existing local image file")
    if args.image and args.vision_manifest:
        parser.error("use --image or --vision-manifest, not both")
    if args.vision_only and not (args.image or args.vision_manifest):
        parser.error("--vision-only requires --image or --vision-manifest")

    if args.vision_only and args.outfit_only:
        parser.error("--vision-only and --outfit-only cannot be combined")
    if args.outfit_only and (args.image or args.vision_manifest):
        parser.error("--outfit-only cannot be combined with vision inputs")
    cases = [] if args.vision_only or args.outfit_only else json.loads(CASES_PATH.read_text(encoding="utf-8"))["cases"]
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

    vision_jobs: list[tuple[Path, dict | None, str | None, str]] = []
    if args.vision_manifest:
        try:
            dataset_id, dataset_scope, prepared_cases = _load_external_vision_manifest(args.vision_manifest)
        except Exception as exc:
            parser.error(f"invalid vision manifest ({type(exc).__name__})")
        vision_jobs = [
            (path, case, dataset_id, dataset_scope)
            for path, case in prepared_cases
        ]
    else:
        checked_in = json.loads(VISION_CASES_PATH.read_text(encoding="utf-8"))["cases"]
        known_paths = {
            (AI_SERVICE_ROOT / "data" / "evaluation" / "images" / case["image_file"]).resolve(): case
            for case in checked_in
        }
        vision_jobs = [
            (
                image.expanduser().resolve(),
                known_paths.get(image.expanduser().resolve()),
                "stylesense-synthetic-vision-smoke-v1" if image.expanduser().resolve() in known_paths else None,
                "synthetic_illustrations" if image.expanduser().resolve() in known_paths else "unlabeled_single_image",
            )
            for image in args.image or []
        ]

    vision_results: list[dict] = []
    for image_path, expected_case, dataset_id, dataset_scope in vision_jobs:
        try:
            result = _run_vision_case(
                image_path,
                expected_case=expected_case,
                dataset_id=dataset_id,
                dataset_scope=dataset_scope,
            )
            print(f"vision {result['id']}: ok; human review pending")
        except Exception as exc:
            result = {"id": expected_case["id"] if expected_case else "unlabeled-image", "error_type": type(exc).__name__, "human_review": "failed live call"}
            failed = True
            print(f"vision {result['id']}: {type(exc).__name__}")
        vision_results.append(result)

    outfit_results: list[dict] = []
    if not args.vision_only:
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
        "vision_summary": _summarize_vision_results(vision_results),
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
