"""Load shared knowledge documents from the configured local source folder."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from app.config import RAG_DOCUMENTS_DIR


@dataclass(frozen=True, slots=True)
class SourceDocument:
    title: str
    content: str
    source: str
    source_title: str | None = None
    publisher: str | None = None
    source_license: str | None = None
    license_url: str | None = None
    accessed_at: str | None = None
    provenance_type: str = "external"
    source_metadata: dict[str, object] | None = None


def load_documents(directory: Path = RAG_DOCUMENTS_DIR) -> list[SourceDocument]:
    documents: list[SourceDocument] = []
    if not directory.exists():
        return documents
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in {".json", ".md", ".txt"}:
            continue
        raw = path.read_text(encoding="utf-8").strip()
        if not raw:
            continue
        if path.suffix.lower() == ".json":
            value = json.loads(raw)
            if isinstance(value, dict) and isinstance(value.get("documents"), list):
                documents.extend(_load_manifest_documents(value, path))
                continue
            content = json.dumps(value, ensure_ascii=False, indent=2)
        else:
            content = raw
        if content.strip():
            documents.append(
                SourceDocument(
                    title=path.stem.replace("_", " ").title(),
                    content=content,
                    source=path.relative_to(directory).as_posix(),
                )
            )
    return documents


def _load_manifest_documents(value: dict, path: Path) -> list[SourceDocument]:
    """Load independently attributable corpus records from one dataset JSON."""
    source_entries = value.get("source_metadata", [])
    sources = {
        item["id"]: item
        for item in source_entries
        if isinstance(item, dict) and isinstance(item.get("id"), str)
    }
    result: list[SourceDocument] = []
    for index, item in enumerate(value["documents"]):
        if not isinstance(item, dict):
            raise ValueError(f"{path.name}: document {index} must be a JSON object")
        try:
            source = sources[item["source_id"]]
            title = item["title"].strip()
            content = item["content"].strip()
            source_ref = source["url"].strip()
        except (KeyError, AttributeError, TypeError) as exc:
            raise ValueError(
                f"{path.name}: document {index} needs title, content, and a valid source_id"
            ) from exc
        if not title or not content or not source_ref:
            raise ValueError(f"{path.name}: document {index} contains an empty required field")
        result.append(
            SourceDocument(
                title=title,
                content=content,
                source=source_ref,
                source_title=source.get("title"),
                publisher=source.get("publisher"),
                source_license=source.get("license"),
                license_url=source.get("license_url"),
                accessed_at=source.get("accessed_at"),
                provenance_type=source.get("provenance_type", "external"),
                source_metadata=source,
            )
        )
    return result
