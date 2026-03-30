"""DOCX extractor using python-docx."""

from __future__ import annotations

from pathlib import Path

from docx import Document


def extract(source: str) -> str:
    """Extract paragraphs and table cells from a DOCX file."""
    path = Path(source)
    if not path.exists():
        raise FileNotFoundError(f"DOCX file not found: {source}")

    doc = Document(str(path))
    parts: list[str] = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                text = cell.text.strip()
                if text:
                    parts.append(text)

    return "\n\n".join(parts)
