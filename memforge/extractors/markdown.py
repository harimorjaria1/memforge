"""Plain-text / Markdown extractor — reads file as-is."""

from __future__ import annotations

from pathlib import Path


def extract(source: str) -> str:
    """Read a Markdown or plain-text file and return its contents."""
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {source}")
    return path.read_text(encoding="utf-8")
