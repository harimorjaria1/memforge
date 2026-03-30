"""PDF extractor using pypdf."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader


def extract(source: str) -> str:
    """Extract all text from a PDF file, one page per line group."""
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"PDF file not found: {source}")

    reader = PdfReader(str(path))
    pages: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        pages.append(text.strip())
    return "\n\n".join(p for p in pages if p)
