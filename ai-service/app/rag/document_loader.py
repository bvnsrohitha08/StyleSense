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
