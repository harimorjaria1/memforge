"""Text chunker — splits long text into overlapping chunks."""

from __future__ import annotations

MAX_TOKENS = 2000
CHARS_PER_TOKEN = 4
MAX_CHARS = MAX_TOKENS * CHARS_PER_TOKEN  # 8000 chars
OVERLAP_CHARS = 200


def chunk_text(text: str) -> list[str]:
    """Split *text* into chunks of at most MAX_CHARS characters with OVERLAP_CHARS overlap."""
    if not text:
        return []

    chunks: list[str] = []
    start = 0
    length = len(text)

    while start < length:
        end = min(start + MAX_CHARS, length)
        chunks.append(text[start:end])
        if end == length:
            break
        start = end - OVERLAP_CHARS

    return chunks
