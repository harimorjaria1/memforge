"""Extractor registry — auto-detects input type and routes to the right extractor."""

from __future__ import annotations

from memforge.extractors.pdf import extract as extract_pdf
from memforge.extractors.docx import extract as extract_docx
from memforge.extractors.markdown import extract as extract_markdown
from memforge.extractors.url import extract as extract_url


def detect_and_extract(source: str) -> str:
    """Detect the type of *source* and delegate to the correct extractor."""
    if source.startswith("http://") or source.startswith("https://"):
        return extract_url(source)
    lower = source.lower()
    if lower.endswith(".pdf"):
        return extract_pdf(source)
    if lower.endswith(".docx"):
        return extract_docx(source)
    # Treat everything else (including .md, .txt, plain text files) as markdown/plain text
    return extract_markdown(source)
