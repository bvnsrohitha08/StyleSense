"""Evaluate the checked-in retrieval probes against the local FAISS index."""

from __future__ import annotations

import json
from pathlib import Path

from app.rag.ingestion_pipeline import get_rag_pipeline

ROOT = Path(__file__).resolve().parents[1]
EVALUATION_PATH = ROOT / "data" / "evaluation" / "rag_queries.json"


def main() -> int:
    evaluation = json.loads(EVALUATION_PATH.read_text(encoding="utf-8"))
    pipeline = get_rag_pipeline()
    pipeline.ensure_index()
    if pipeline.store.count() == 0:
        raise SystemExit("FAISS index is empty; build the knowledge index first")

    hits = 0
    reciprocal_ranks: list[float] = []
    failures: list[str] = []
    for case in evaluation["queries"]:
        expected = set(case["expected_sources"])
        results = pipeline.retrieve(case["query"], limit=5)
        source_positions = [
            position
            for position, item in enumerate(results, start=1)
            if item["source"] in expected
        ]
        if source_positions:
            hits += 1
            reciprocal_ranks.append(1.0 / min(source_positions))
        else:
            reciprocal_ranks.append(0.0)
            failures.append(case["id"])
    total = len(evaluation["queries"])
    recall = hits / total if total else 0.0
    mrr = sum(reciprocal_ranks) / total if total else 0.0
    print(f"queries={total} recall@5={recall:.3f} mrr@5={mrr:.3f}")
    print(f"source misses ({len(failures)}): {', '.join(failures) if failures else 'none'}")
    return 0 if recall >= 0.75 else 1


if __name__ == "__main__":
    raise SystemExit(main())
