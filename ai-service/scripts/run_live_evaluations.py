"""Run live GPT-OSS and optional Qwen checks and save outputs for human review."""

from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import sys
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from app.config import AI_SERVICE_ROOT, GROQ_API_KEY, VISION_MAX_IMAGE_BYTES
from app.schemas.chat import FashionChatRequest
from app.services.fashion_chat_service import generate_fashion_reply
from app.services.vision_service import analyze_image
from app.utils.image_input import validate_image_reference

CASES_PATH = AI_SERVICE_ROOT / "data" / "evaluation" / "assistant_quality_cases.json"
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
    return {
        "id": case["id"],
        "model": model,
        "response": reply,
        "sources": sources,
        "end_to_end_seconds": round(perf_counter() - started, 4),
        "provider_metrics": metrics,
        "review_criteria": case["review_criteria"],
        "human_review": "pending",
    }


def _run_vision_case(image_path: Path) -> dict:
    metrics: dict[str, int | float | None] = {}
    started = perf_counter()
    response = analyze_image(
        "Describe visible clothing and accessories. Identify colors and patterns; list uncertain details.",
        _image_data_url(image_path),
        metrics_callback=metrics.update,
    )
    return {
        "model": response.model,
        "response": response.model_dump(exclude={"model"}),
        "end_to_end_seconds": round(perf_counter() - started, 4),
        "provider_metrics": metrics,
        "human_review": "pending; compare with visible evidence and do not infer personal attributes",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--image", type=Path, help="optional consented JPEG/PNG/WebP image for Qwen")
    args = parser.parse_args()
    if not GROQ_API_KEY:
        print("GROQ_API_KEY is not configured. Set it in ai-service/.env locally; do not pass it on the command line.", file=sys.stderr)
        return 2
    if args.image is not None and not args.image.expanduser().is_file():
        parser.error("--image must refer to an existing local image file")

    cases = json.loads(CASES_PATH.read_text(encoding="utf-8"))["cases"]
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

    vision_result = None
    if args.image is not None:
        try:
            vision_result = _run_vision_case(args.image.expanduser().resolve())
            print("vision Qwen: ok; human review pending")
        except Exception as exc:
            vision_result = {"error_type": type(exc).__name__, "human_review": "failed live call"}
            failed = True
            print(f"vision Qwen: {type(exc).__name__}")

    report = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "text_cases": text_results,
        "vision_case": vision_result,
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
