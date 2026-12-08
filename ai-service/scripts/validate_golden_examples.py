"""Validate golden assistant examples against current knowledge and assets."""

from __future__ import annotations

import json
from pathlib import Path

AI_ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = AI_ROOT / "data" / "knowledge"
EVAL_DIR = AI_ROOT / "data" / "evaluation"
GOLDEN_PATH = EVAL_DIR / "golden_assistant_examples.json"


def validate() -> tuple[int, int]:
    golden = json.loads(GOLDEN_PATH.read_text(encoding="utf-8"))
    if golden.get("schema_version") != 1:
        raise ValueError("Unsupported golden dataset schema_version")
    if golden.get("review_status") != "source_checked_pending_human_approval":
        raise ValueError("Golden examples must disclose their human-approval status")

    available_sources: set[str] = set()
    for path in KNOWLEDGE_DIR.glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        available_sources.update(item["url"] for item in data.get("source_metadata", []))

    text_cases = golden.get("text_cases", [])
    image_cases = golden.get("vision_cases", [])
    if not text_cases or not image_cases:
        raise ValueError("Golden dataset must include text and vision cases")
    ids: set[str] = set()
    for case in text_cases:
        case_id = case.get("id")
        if not case_id or case_id in ids:
            raise ValueError(f"Missing or duplicate case id: {case_id!r}")
        ids.add(case_id)
        if not case.get("reference_answer", "").strip():
            raise ValueError(f"{case_id}: reference_answer is required")
        if not case.get("required_behaviors") or not case.get("source_refs"):
            raise ValueError(f"{case_id}: required_behaviors and source_refs are required")
        unknown_sources = set(case["source_refs"]) - available_sources
        if unknown_sources:
            raise ValueError(f"{case_id}: unknown source refs: {sorted(unknown_sources)}")
        if case.get("case_review", {}).get("status") != golden["review_status"]:
            raise ValueError(f"{case_id}: review status must match the dataset status")
        if not isinstance(case.get("message"), str) or not case["message"].strip():
            raise ValueError(f"{case_id}: a non-empty message is required")
        if not isinstance(case.get("user_context", {}), dict):
            raise ValueError(f"{case_id}: user_context must be an object")

    image_root = (EVAL_DIR / "images").resolve()
    for case in image_cases:
        case_id = case.get("id")
        if not case_id or case_id in ids:
            raise ValueError(f"Missing or duplicate case id: {case_id!r}")
        ids.add(case_id)
        image_path = (EVAL_DIR / case.get("image_file", "")).resolve()
        if image_root not in image_path.parents or not image_path.is_file():
            raise ValueError(f"{case_id}: image must exist beneath data/evaluation/images")
        if not case.get("expected_visible_items") or not case.get("expected_uncertainties"):
            raise ValueError(f"{case_id}: expected labels and uncertainties are required")
        if case.get("asset_review", {}).get("status") != "visually_checked_synthetic_asset_pending_human_approval":
            raise ValueError(f"{case_id}: synthetic asset review status must be explicit")

    return len(text_cases), len(image_cases)


if __name__ == "__main__":
    text_count, image_count = validate()
    print(
        f"OK {text_count} text and {image_count} synthetic vision golden examples; "
        "source checked, human owner approval still pending"
    )
