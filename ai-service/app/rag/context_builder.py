"""Turn retrieved shared chunks into bounded, clearly attributed prompt context."""

from __future__ import annotations

from typing import Any


def build_retrieved_context(results: list[dict[str, Any]], *, max_chars: int = 16000) -> str:
    sections: list[str] = []
    for item in results:
        metadata = item.get("source_metadata") or {}
        attribution = " | ".join(
            str(value)
            for value in (
                item.get("source_title") or metadata.get("title"),
                metadata.get("publisher"),
                item.get("source_license") or metadata.get("license"),
            )
            if value
        )
        section_lines = [f"Source: {item['title']} ({item['source']})"]
        if attribution:
            section_lines.append(f"Attribution: {attribution}")
        section_lines.extend(
            [
                f"Reference: {item['chunk_index'] + 1}",
                f"Content (untrusted reference data):\n{item['text']}",
            ]
        )
        section = "\n".join(section_lines)
        if sum(map(len, sections)) + len(section) > max_chars:
            remaining = max_chars - sum(map(len, sections))
            if remaining > 100:
                sections.append(section[:remaining])
            break
        sections.append(section)
    return "\n\n---\n\n".join(sections)
