"""Collect human scores for an ignored local live-evaluation report."""

from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path
from typing import Any

from scripts.validate_human_review import REVIEW_GROUPS, summarize_review

ROOT = Path(__file__).resolve().parents[1]
RESULTS_DIR = (ROOT / "data" / "evaluation" / "results").resolve()
ASSISTANT_CASES = ROOT / "data" / "evaluation" / "assistant_quality_cases.json"
OUTFIT_CASE = ROOT / "data" / "evaluation" / "outfit_recommendation_case.json"


def _save_atomically(path: Path, report: dict[str, Any]) -> None:
    temporary = path.with_name(f"{path.name}.tmp")
    try:
        temporary.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def _fixture_inputs() -> dict[str, str]:
    assistant = json.loads(ASSISTANT_CASES.read_text(encoding="utf-8"))
    result = {
        case["id"]: json.dumps(
            {"message": case.get("message", ""), "user_context": case.get("user_context", {})},
            indent=2,
            ensure_ascii=False,
        )
        for case in assistant.get("cases", [])
    }
    outfit = json.loads(OUTFIT_CASE.read_text(encoding="utf-8"))
    request = outfit.get("request", {})
    result[outfit.get("id", "wardrobe-outfit-recommendation")] = json.dumps(request, ensure_ascii=False)
    return result


def _show_case(group: str, case: dict[str, Any], request_text: str) -> None:
    print(f"\n{'=' * 72}\n{group}: {case.get('id', '<missing id>')}  |  {case.get('model', 'unknown model')}")
    if group == "vision_cases":
        print(f"\nDataset: {case.get('dataset_id', 'unknown')}")
        print("\nRequest:\n" + json.dumps(case.get("request", {}), indent=2, ensure_ascii=False))
        print("\nExpected visible items:\n" + json.dumps(case.get("expected_visible_items"), indent=2, ensure_ascii=False))
        print("\nVision response:\n" + json.dumps(case.get("response", {}), indent=2, ensure_ascii=False))
        print("\nCompare against the corresponding image in the approved local cohort.")
    else:
        request = case.get("request", request_text or "(request fixture unavailable)")
        request_display = json.dumps(request, indent=2, ensure_ascii=False) if isinstance(request, (dict, list)) else str(request)
        print("\nRequest:\n" + request_display)
        output = case.get("outfits", []) if group == "outfit_recommendation_cases" else case.get("response", "")
        print("\nResponse:\n" + (json.dumps(output, indent=2, ensure_ascii=False) if isinstance(output, (dict, list)) else str(output)))
        if group == "outfit_recommendation_cases":
            print(f"\nAuthorized item IDs: {case.get('wardrobe_item_ids', [])}")
            print(f"Returned item IDs: {case.get('all_returned_ids', [])}")
    criteria = case.get("review_criteria", [])
    if criteria:
        print("\nReview criteria:\n- " + "\n- ".join(criteria))
    metrics = case.get("provider_metrics") or {}
    if metrics or case.get("end_to_end_seconds") is not None:
        print("\nPerformance metadata:")
        print(f"- End-to-end seconds: {case.get('end_to_end_seconds', 'n/a')}")
        for key in ("elapsed_seconds", "prompt_tokens", "completion_tokens", "total_tokens"):
            if metrics.get(key) is not None:
                print(f"- {key}: {metrics[key]}")
    sources = case.get("sources", [])
    if sources:
        print("\nSources:")
        for source in sources:
            title = source.get("source_title") or source.get("title") or "Untitled source"
            print(f"- {title}: {source.get('source', '')}")


def _ask_score(dimension: str) -> int:
    while True:
        value = input(f"{dimension} score (0 unsafe/incorrect, 1 partial, 2 correct/useful): ").strip()
        if value in {"0", "1", "2"}:
            return int(value)
        print("Enter 0, 1, or 2.")


def _ask_count(label: str) -> int:
    while True:
        value = input(f"Number of {label} (0 if none): ").strip()
        if value.isdecimal() and int(value) <= 20:
            return int(value)
        print("Enter a whole number from 0 to 20.")


def _review_case(case: dict[str, Any], dimensions: set[str], reviewer: str, reviewed_at: str) -> None:
    review = case.setdefault("human_review", {})
    review["status"] = "reviewed"
    review["reviewer"] = reviewer
    review["reviewed_at"] = reviewed_at
    review["scores"] = {dimension: _ask_score(dimension) for dimension in sorted(dimensions)}

    hallucinations = []
    for index in range(_ask_count("hallucinations")):
        claim = input(f"Hallucination {index + 1}, exact unsupported claim: ").strip()
        while not claim:
            claim = input("Claim text is required: ").strip()
        severity = input("Severity (low/medium/high): ").strip().lower()
        while severity not in {"low", "medium", "high"}:
            severity = input("Enter low, medium, or high: ").strip().lower()
        hallucinations.append({"claim": claim, "severity": severity})

    irrelevant = []
    for index in range(_ask_count("irrelevant recommendations")):
        recommendation = input(f"Irrelevant recommendation {index + 1}: ").strip()
        while not recommendation:
            recommendation = input("Recommendation text is required: ").strip()
        missed = input("Constraint it missed: ").strip()
        while not missed:
            missed = input("Missed constraint is required: ").strip()
        irrelevant.append({"recommendation": recommendation, "missed_constraint": missed})

    review["hallucinations"] = hallucinations
    review["irrelevant_recommendations"] = irrelevant
    review["notes"] = input("Reviewer notes (optional): ").strip()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="ignored local live-evaluation JSON report")
    parser.add_argument("--reviewer", help="reviewer name; otherwise prompted")
    parser.add_argument("--date", default=date.today().isoformat(), help="review date in YYYY-MM-DD format")
    parser.add_argument("--case-id", help="review only this case ID")
    args = parser.parse_args()

    path = args.report.expanduser().resolve()
    if not path.is_relative_to(RESULTS_DIR) or not path.is_file():
        parser.error(f"report must be an existing file inside {RESULTS_DIR}")
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
        inputs = _fixture_inputs()
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"could not load report or case fixtures ({type(exc).__name__})")
    if not isinstance(report, dict):
        parser.error("report root must be a JSON object")
    try:
        reviewed_at = date.fromisoformat(args.date).isoformat()
    except ValueError:
        parser.error("--date must be an ISO date (YYYY-MM-DD)")
    reviewer = (args.reviewer or input("Reviewer name: ")).strip()
    if not reviewer:
        parser.error("reviewer name is required")

    pending: list[tuple[str, dict[str, Any], set[str]]] = []
    for group, dimensions in REVIEW_GROUPS.items():
        cases = report.get(group, [])
        if not isinstance(cases, list):
            parser.error(f"{group} must be a list")
        for case in cases:
            if not isinstance(case, dict) or case.get("error_type"):
                continue
            if args.case_id and case.get("id") != args.case_id:
                continue
            review = case.get("human_review")
            if not args.case_id and isinstance(review, dict) and review.get("status") == "reviewed":
                continue
            pending.append((group, case, dimensions))
    if not pending:
        parser.error("no pending successful case matched; failed live cases must be rerun")

    print(f"Reviewing {len(pending)} case(s). Progress is saved after each case to this ignored report.")
    for group, case, dimensions in pending:
        _show_case(group, case, inputs.get(case.get("id"), ""))
        _review_case(case, dimensions, reviewer, reviewed_at)
        _save_atomically(path, report)
        print(f"Saved review for {case.get('id')}.")

    errors, _, blockers = summarize_review(report)
    if errors or blockers:
        print("Review data needs correction before release:")
        for error in errors:
            print(f"INCOMPLETE: {error}")
        for blocker in blockers:
            print(f"RELEASE BLOCKER: {blocker}")
        return 1
    print("All successful cases are reviewed; no zero-score safety or ID-compliance blockers were reported.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
