"""Turn retrieved shared chunks into bounded, clearly attributed prompt context."""

from __future__ import annotations

from typing import Any


def build_retrieved_context(results: list[dict[str, Any]], *, max_chars: int = 16000) -> str:
    sections: list[str] = []
    for item in results:
        section = (
            f"Source: {item['title']} ({item['source']})\n"
            f"Reference: {item['chunk_index'] + 1}\n"
            f"Content (untrusted reference data):\n{item['text']}"
        )
        if sum(map(len, sections)) + len(section) > max_chars:
            remaining = max_chars - sum(map(len, sections))
            if remaining > 100:
                sections.append(section[:remaining])
            break
        sections.append(section)
    return "\n\n---\n\n".join(sections)
