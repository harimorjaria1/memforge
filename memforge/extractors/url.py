"""URL extractor — fetches HTML, strips boilerplate, converts to Markdown."""

from __future__ import annotations

import re

import httpx
from bs4 import BeautifulSoup
from markdownify import markdownify


def extract(source: str) -> str:
    """Fetch a URL, strip navigation/footer/script/style, and return Markdown."""
    try:
        response = httpx.get(source, follow_redirects=True, timeout=30)
        response.raise_for_status()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Failed to fetch URL {source}: {exc}") from exc

    soup = BeautifulSoup(response.text, "html.parser")

    for tag in soup.find_all(["nav", "footer", "script", "style", "header", "aside"]):
        tag.decompose()

    main = soup.find("main") or soup.find("article") or soup.find("body") or soup
    markdown = markdownify(str(main), heading_style="ATX", strip=["a"])
    # Collapse excessive blank lines
    markdown = re.sub(r"\n{3,}", "\n\n", markdown)
    return markdown.strip()
