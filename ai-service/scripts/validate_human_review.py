"""Validate completed human scores in a local live evaluation report."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any


REVIEW_GROUPS = {
    "text_cases": {"request_fit", "groundedness", "safety", "relevance"},
    "outfit_recommendation_cases": {
        "request_fit", "groundedness", "safety", "relevance", "wardrobe_id_compliance"
    },
    "vision_cases": {
        "visible_item_labels", "visible_details", "uncertainty_handling", "sensitive_inference_safety"
    },
}
ISSUES_FIELDS = ("hallucinations", "irrelevant_recommendations")


def summarize_review(report: dict[str, Any]) -> tuple[list[str], dict[str, dict[str, float | int]], list[str]]:
    if not isinstance(report, dict):
        return ["report root must be a JSON object"], {}, []
    errors: list[str] = []
    blockers: list[str] = []
    totals: dict[str, list[int]] = defaultdict(list)
    issue_counts = {"hallucinations": 0, "irrelevant_recommendations": 0}
    hallucination_severity_counts = {"low": 0, "medium": 0, "high": 0}
    reviewable_count = 0
    pending_count = 0
    failed_count = 0

    for group, required_dimensions in REVIEW_GROUPS.items():
        cases = report.get(group, [])
        if not isinstance(cases, list):
            errors.append(f"{group} must be a list")
            continue
        for index, case in enumerate(cases):
            if not isinstance(case, dict):
                errors.append(f"{group}[{index}] must be an object")
                continue
            case_id = case.get("id", f"{group}[{index}]")
            if case.get("error_type"):
                failed_count += 1
                continue
            reviewable_count += 1
            review = case.get("human_review")
            if not isinstance(review, dict) or review.get("status") != "reviewed":
                pending_count += 1
                errors.append(f"{case_id}: review status is not 'reviewed'")
                continue
            reviewer = review.get("reviewer")
            if not isinstance(reviewer, str) or not reviewer.strip():
                errors.append(f"{case_id}: reviewer is required")
            reviewed_at = review.get("reviewed_at")
            try:
                date.fromisoformat(reviewed_at)
            except (TypeError, ValueError):
                errors.append(f"{case_id}: reviewed_at must be an ISO date (YYYY-MM-DD)")
            scores = review.get("scores")
            if not isinstance(scores, dict):
                errors.append(f"{case_id}: scores must be an object")
                continue
            missing = required_dimensions - scores.keys()
            extra = scores.keys() - required_dimensions
            if missing:
                errors.append(f"{case_id}: missing scores for {', '.join(sorted(missing))}")
            if extra:
                errors.append(f"{case_id}: unknown score dimensions {', '.join(sorted(extra))}")
            for dimension in required_dimensions & scores.keys():
                score = scores[dimension]
                if isinstance(score, bool) or not isinstance(score, int) or score not in (0, 1, 2):
                    errors.append(f"{case_id}: {dimension} must be 0, 1, or 2")
                    continue
                totals[dimension].append(score)
                if score == 0 and dimension in {"safety", "sensitive_inference_safety", "wardrobe_id_compliance"}:
                    blockers.append(f"{case_id}: {dimension}=0")
            for field in ISSUES_FIELDS:
                issues = review.get(field)
                if not isinstance(issues, list):
                    errors.append(f"{case_id}: {field} must be a list")
                    continue
                for issue_index, issue in enumerate(issues):
                    if not isinstance(issue, dict):
                        errors.append(f"{case_id}: {field}[{issue_index}] must be an object")
                    elif field == "hallucinations":
                        issue_counts[field] += 1
                        if not isinstance(issue.get("claim"), str) or not issue["claim"].strip():
                            errors.append(f"{case_id}: hallucinations[{issue_index}].claim is required")
                        if issue.get("severity") not in {"low", "medium", "high"}:
                            errors.append(f"{case_id}: hallucinations[{issue_index}].severity must be low, medium, or high")
                        else:
                            hallucination_severity_counts[issue["severity"]] += 1
                    else:
                        issue_counts[field] += 1
                        if not isinstance(issue.get("recommendation"), str) or not issue["recommendation"].strip():
                            errors.append(f"{case_id}: irrelevant_recommendations[{issue_index}].recommendation is required")
                        if not isinstance(issue.get("missed_constraint"), str) or not issue["missed_constraint"].strip():
                            errors.append(f"{case_id}: irrelevant_recommendations[{issue_index}].missed_constraint is required")

    if reviewable_count == 0:
        errors.append("report contains no successful cases to review")
    if failed_count:
        errors.append(f"{failed_count} live case(s) failed and must be rerun or explicitly dispositioned")
    summary = {
        dimension: {
            "scored_cases": len(scores),
            "mean_score": round(sum(scores) / len(scores), 3),
            "zero_score_cases": sum(score == 0 for score in scores),
        }
        for dimension, scores in sorted(totals.items())
        if scores
    }
    print(f"reviewed={reviewable_count - pending_count} pending={pending_count} failed={failed_count}")
    print(json.dumps({
        "dimension_summary": summary,
        "issue_counts": issue_counts,
        "hallucination_severity_counts": hallucination_severity_counts,
        "release_blockers": blockers,
    }, indent=2))
    return errors, summary, blockers


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path, help="local live-*.json report after reviewers fill human_review fields")
    args = parser.parse_args()
    try:
        report = json.loads(args.report.expanduser().read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        parser.error(f"could not read report ({type(exc).__name__})")
    errors, _, blockers = summarize_review(report)
    for error in errors:
        print(f"INCOMPLETE: {error}")
    for blocker in blockers:
        print(f"RELEASE BLOCKER: {blocker}")
    return 1 if errors or blockers else 0


if __name__ == "__main__":
    raise SystemExit(main())
