"""Deterministic overlapping text chunking for fashion knowledge documents."""

from __future__ import annotations

import re


def split_text(text: str, *, chunk_size: int = 900, overlap: int = 140) -> list[str]:
    if chunk_size < 100:
        raise ValueError("chunk_size must be at least 100 characters")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be non-negative and smaller than chunk_size")

    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(start + chunk_size, len(clean))
        if end < len(clean):
            boundary = clean.rfind(" ", start + chunk_size // 2, end)
            if boundary > start:
                end = boundary
        piece = clean[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= len(clean):
            break
        next_start = max(start + 1, end - overlap)
        while next_start < end and clean[next_start] != " ":
            next_start += 1
        start = next_start
    return chunks
