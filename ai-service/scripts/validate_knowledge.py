"""Check corpus schema, provenance, and conservative reuse-license policy."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from app.rag.text_splitter import split_text

ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / "data" / "knowledge"
EVALUATION_MAX_DOCUMENTS = 100
EVALUATION_MAX_CHARS = 500_000
ACCESS_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PUBLICATION_DATE = re.compile(r"^(?:\d{4}|\d{4}-\d{2}-\d{2}|current)$")
EXPECTED_DATASETS = {
    "body_proportion_guides.json",
    "color_combinations.json",
    "fabric_guides.json",
    "fashion_aesthetics.json",
    "fashion_trends.json",
    "occasion_guides.json",
    "styling_guidelines.json",
}


def validate_source(source: dict[str, Any], path: Path) -> None:
    required = {"id", "title", "authors", "publisher", "published", "url", "license", "provenance_type", "accessed_at", "limitations", "review_status"}
    missing = sorted(required - source.keys())
    if missing:
        raise ValueError(f"{path.name}: source metadata missing {', '.join(missing)}")
    if not isinstance(source["authors"], list) or not source["authors"]:
        raise ValueError(f"{path.name}: {source['id']} needs at least one author/creator")
    if not ACCESS_DATE.fullmatch(source["accessed_at"]):
        raise ValueError(f"{path.name}: {source['id']} has invalid accessed_at date")
    if not isinstance(source["published"], str) or not PUBLICATION_DATE.fullmatch(source["published"]):
        raise ValueError(f"{path.name}: {source['id']} has invalid publication date/year")
    if source["review_status"] not in {"source_and_license_reviewed", "editorial_reviewed"}:
        raise ValueError(f"{path.name}: {source['id']} is not marked as reviewed")

    kind = source["provenance_type"]
    license_text = source["license"].lower()
    if "noncommercial" in license_text or "no derivatives" in license_text or "cc by-nc" in license_text or "cc by-nd" in license_text:
        raise ValueError(f"{path.name}: restrictive source license is not allowed: {source['id']}")
    if kind == "cc_by_4.0":
        if not source.get("license_url", "").startswith("https://creativecommons.org/licenses/by/4.0"):
            raise ValueError(f"{path.name}: {source['id']} must link the CC BY 4.0 license")
        if not source["url"].startswith("https://"):
            raise ValueError(f"{path.name}: external source URLs must use HTTPS")
    elif kind == "public_domain_us_government":
        if not source.get("license_url", "").startswith("https://www.govinfo.gov/"):
            raise ValueError(f"{path.name}: {source['id']} must cite the Title 17 government-work provision")
        if not source["url"].startswith("https://"):
            raise ValueError(f"{path.name}: external source URLs must use HTTPS")
    elif kind == "project_authored":
        if not source["url"].startswith("project://") or "project-authored" not in license_text:
            raise ValueError(f"{path.name}: project-authored sources need project:// provenance")
    else:
        raise ValueError(f"{path.name}: unapproved provenance type {kind!r}")


def validate_dataset(path: Path) -> tuple[int, int]:
    dataset = json.loads(path.read_text(encoding="utf-8"))
    if dataset.get("schema_version") != 1 or not dataset.get("dataset_id"):
        raise ValueError(f"{path.name}: expected schema_version 1 and dataset_id")
    if not dataset.get("content_policy"):
        raise ValueError(f"{path.name}: content_policy is required")
    sources = dataset.get("source_metadata")
    documents = dataset.get("documents")
    if not isinstance(sources, list) or not isinstance(documents, list) or not documents:
        raise ValueError(f"{path.name}: source_metadata and non-empty documents arrays are required")
    source_ids: set[str] = set()
    for source in sources:
        validate_source(source, path)
        if source["id"] in source_ids:
            raise ValueError(f"{path.name}: duplicate source id {source['id']}")
        source_ids.add(source["id"])

    seen_docs: set[tuple[str, str]] = set()
    total_chars = 0
    chunks = 0
    for index, document in enumerate(documents):
        if not all(document.get(key) for key in ("title", "source_id", "content", "tags")):
            raise ValueError(f"{path.name}: document {index} is missing title/source_id/content/tags")
        if document["source_id"] not in source_ids:
            raise ValueError(f"{path.name}: document {index} points at unknown source_id")
        identity = (document["title"], document["source_id"])
        if identity in seen_docs:
            raise ValueError(f"{path.name}: duplicate title/source_id pair {identity}")
        seen_docs.add(identity)
        if len(document["content"]) < 160:
            raise ValueError(f"{path.name}: document {document['title']!r} is too short to be useful")
        total_chars += len(document["content"])
        chunks += len(split_text(document["content"]))
    return len(documents), total_chars


def main() -> int:
    paths = sorted(DATASET_DIR.glob("*.json"))
    if {path.name for path in paths} != EXPECTED_DATASETS:
        missing = sorted(EXPECTED_DATASETS - {path.name for path in paths})
        unexpected = sorted({path.name for path in paths} - EXPECTED_DATASETS)
        raise SystemExit(f"Unexpected knowledge datasets; missing={missing}, unexpected={unexpected}")
    document_count = 0
    char_count = 0
    for path in paths:
        docs, chars = validate_dataset(path)
        document_count += docs
        char_count += chars
        print(f"OK {path.name}: {docs} documents, {chars} content characters")
    if document_count > EVALUATION_MAX_DOCUMENTS or char_count > EVALUATION_MAX_CHARS:
        raise SystemExit("Corpus exceeds the protected ingestion endpoint limits")
    print(f"Validated {len(paths)} datasets, {document_count} documents, {char_count} characters")
    print("License gate: CC BY 4.0, U.S. federal public-domain sources, or project-authored only")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
