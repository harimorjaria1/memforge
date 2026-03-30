"""Tests for memforge extractors."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch, PropertyMock

import pytest

from memforge.extractors.markdown import extract as extract_markdown
from memforge.extractors.pdf import extract as extract_pdf
from memforge.extractors.docx import extract as extract_docx
from memforge.extractors.url import extract as extract_url
from memforge.extractors import detect_and_extract


# ---------------------------------------------------------------------------
# Markdown extractor
# ---------------------------------------------------------------------------

class TestMarkdownExtractor:
    def test_returns_file_contents(self, tmp_path):
        """extract_markdown reads and returns the file contents as-is."""
        sample = "# Hello\n\nThis is a test document."
        f = tmp_path / "test.md"
        f.write_text(sample, encoding="utf-8")
        result = extract_markdown(str(f))
        assert result == sample

    def test_returns_plain_text_file_contents(self, tmp_path):
        """extract_markdown works on plain .txt files too."""
        content = "Line one\nLine two\nLine three"
        f = tmp_path / "notes.txt"
        f.write_text(content, encoding="utf-8")
        result = extract_markdown(str(f))
        assert result == content

    def test_file_not_found_raises(self):
        """extract_markdown raises FileNotFoundError for missing files."""
        with pytest.raises(FileNotFoundError, match="not found"):
            extract_markdown("/tmp/does_not_exist_xyz.md")


# ---------------------------------------------------------------------------
# PDF extractor
# ---------------------------------------------------------------------------

class TestPdfExtractor:
    def test_extracts_text_from_pages(self, tmp_path):
        """extract_pdf joins page text with double newlines."""
        # Create a dummy file so path.exists() returns True
        fake_pdf = tmp_path / "doc.pdf"
        fake_pdf.write_bytes(b"%PDF-1.4 fake")

        mock_page1 = MagicMock()
        mock_page1.extract_text.return_value = "Page one content"
        mock_page2 = MagicMock()
        mock_page2.extract_text.return_value = "Page two content"

        mock_reader = MagicMock()
        mock_reader.pages = [mock_page1, mock_page2]

        with patch("memforge.extractors.pdf.PdfReader", return_value=mock_reader):
            result = extract_pdf(str(fake_pdf))

        assert "Page one content" in result
        assert "Page two content" in result
        assert result == "Page one content\n\nPage two content"

    def test_skips_empty_pages(self, tmp_path):
        """extract_pdf skips pages that return empty or None text."""
        fake_pdf = tmp_path / "doc.pdf"
        fake_pdf.write_bytes(b"%PDF-1.4 fake")

        mock_page1 = MagicMock()
        mock_page1.extract_text.return_value = "Real content"
        mock_page2 = MagicMock()
        mock_page2.extract_text.return_value = None  # blank page

        mock_reader = MagicMock()
        mock_reader.pages = [mock_page1, mock_page2]

        with patch("memforge.extractors.pdf.PdfReader", return_value=mock_reader):
            result = extract_pdf(str(fake_pdf))

        assert result == "Real content"

    def test_file_not_found_raises(self):
        """extract_pdf raises FileNotFoundError for missing files."""
        with pytest.raises(FileNotFoundError, match="PDF file not found"):
            extract_pdf("/tmp/no_such_file.pdf")


# ---------------------------------------------------------------------------
# DOCX extractor
# ---------------------------------------------------------------------------

class TestDocxExtractor:
    def test_extracts_paragraphs(self, tmp_path):
        """extract_docx joins paragraph text."""
        fake_docx = tmp_path / "doc.docx"
        fake_docx.write_bytes(b"PK fake docx")

        mock_para1 = MagicMock()
        mock_para1.text = "First paragraph"
        mock_para2 = MagicMock()
        mock_para2.text = "Second paragraph"
        mock_para_empty = MagicMock()
        mock_para_empty.text = ""  # should be skipped

        mock_doc = MagicMock()
        mock_doc.paragraphs = [mock_para1, mock_para2, mock_para_empty]
        mock_doc.tables = []

        with patch("memforge.extractors.docx.Document", return_value=mock_doc):
            result = extract_docx(str(fake_docx))

        assert "First paragraph" in result
        assert "Second paragraph" in result
        assert result == "First paragraph\n\nSecond paragraph"

    def test_extracts_table_cells(self, tmp_path):
        """extract_docx also extracts text from table cells."""
        fake_docx = tmp_path / "doc.docx"
        fake_docx.write_bytes(b"PK fake docx")

        mock_cell = MagicMock()
        mock_cell.text = "Cell content"
        mock_row = MagicMock()
        mock_row.cells = [mock_cell]
        mock_table = MagicMock()
        mock_table.rows = [mock_row]

        mock_doc = MagicMock()
        mock_doc.paragraphs = []
        mock_doc.tables = [mock_table]

        with patch("memforge.extractors.docx.Document", return_value=mock_doc):
            result = extract_docx(str(fake_docx))

        assert "Cell content" in result

    def test_file_not_found_raises(self):
        """extract_docx raises FileNotFoundError for missing files."""
        with pytest.raises(FileNotFoundError, match="DOCX file not found"):
            extract_docx("/tmp/no_such_file.docx")


# ---------------------------------------------------------------------------
# URL extractor
# ---------------------------------------------------------------------------

class TestUrlExtractor:
    def _make_mock_response(self, html: str) -> MagicMock:
        mock_resp = MagicMock()
        mock_resp.text = html
        mock_resp.raise_for_status.return_value = None
        return mock_resp

    def test_returns_markdown_from_html(self):
        """extract_url converts HTML body text to Markdown."""
        html = "<html><body><h1>Hello World</h1><p>Some content here.</p></body></html>"
        mock_resp = self._make_mock_response(html)

        with patch("memforge.extractors.url.httpx.get", return_value=mock_resp):
            result = extract_url("https://example.com")

        assert "Hello World" in result
        assert "Some content here" in result

    def test_strips_nav_and_footer(self):
        """extract_url removes nav, footer, script, and style tags."""
        html = (
            "<html><body>"
            "<nav>Navigation menu</nav>"
            "<main><p>Main content</p></main>"
            "<footer>Footer text</footer>"
            "<script>alert('js')</script>"
            "<style>body { color: red; }</style>"
            "</body></html>"
        )
        mock_resp = self._make_mock_response(html)

        with patch("memforge.extractors.url.httpx.get", return_value=mock_resp):
            result = extract_url("https://example.com")

        assert "Navigation menu" not in result
        assert "Footer text" not in result
        assert "alert" not in result
        assert "color: red" not in result
        assert "Main content" in result

    def test_prefers_main_element(self):
        """extract_url uses <main> when available."""
        html = (
            "<html><body>"
            "<p>Outside main</p>"
            "<main><p>Inside main</p></main>"
            "</body></html>"
        )
        mock_resp = self._make_mock_response(html)

        with patch("memforge.extractors.url.httpx.get", return_value=mock_resp):
            result = extract_url("https://example.com")

        assert "Inside main" in result

    def test_http_error_raises_runtime_error(self):
        """extract_url raises RuntimeError on HTTP failure."""
        import httpx as _httpx

        with patch("memforge.extractors.url.httpx.get", side_effect=_httpx.HTTPError("connection refused")):
            with pytest.raises(RuntimeError, match="Failed to fetch URL"):
                extract_url("https://bad-domain.invalid")


# ---------------------------------------------------------------------------
# detect_and_extract routing
# ---------------------------------------------------------------------------

class TestDetectAndExtract:
    def test_routes_pdf_by_extension(self, tmp_path):
        """detect_and_extract routes .pdf to the PDF extractor."""
        fake = tmp_path / "doc.pdf"
        fake.write_bytes(b"%PDF fake")

        mock_page = MagicMock()
        mock_page.extract_text.return_value = "PDF content"
        mock_reader = MagicMock()
        mock_reader.pages = [mock_page]

        with patch("memforge.extractors.pdf.PdfReader", return_value=mock_reader):
            result = detect_and_extract(str(fake))

        assert "PDF content" in result

    def test_routes_docx_by_extension(self, tmp_path):
        """detect_and_extract routes .docx to the DOCX extractor."""
        fake = tmp_path / "doc.docx"
        fake.write_bytes(b"PK fake")

        mock_para = MagicMock()
        mock_para.text = "DOCX content"
        mock_doc = MagicMock()
        mock_doc.paragraphs = [mock_para]
        mock_doc.tables = []

        with patch("memforge.extractors.docx.Document", return_value=mock_doc):
            result = detect_and_extract(str(fake))

        assert "DOCX content" in result

    def test_routes_https_url(self):
        """detect_and_extract routes https:// URLs to the URL extractor."""
        html = "<html><body><p>URL content</p></body></html>"
        mock_resp = MagicMock()
        mock_resp.text = html
        mock_resp.raise_for_status.return_value = None

        with patch("memforge.extractors.url.httpx.get", return_value=mock_resp):
            result = detect_and_extract("https://example.com/page")

        assert "URL content" in result

    def test_routes_http_url(self):
        """detect_and_extract routes http:// URLs to the URL extractor."""
        html = "<html><body><p>HTTP content</p></body></html>"
        mock_resp = MagicMock()
        mock_resp.text = html
        mock_resp.raise_for_status.return_value = None

        with patch("memforge.extractors.url.httpx.get", return_value=mock_resp):
            result = detect_and_extract("http://example.com/page")

        assert "HTTP content" in result

    def test_routes_md_to_markdown(self, tmp_path):
        """detect_and_extract routes .md files to the markdown extractor."""
        f = tmp_path / "readme.md"
        f.write_text("# My Doc\n\nSome text.", encoding="utf-8")
        result = detect_and_extract(str(f))
        assert "# My Doc" in result

    def test_routes_unknown_extension_to_markdown(self, tmp_path):
        """detect_and_extract routes unknown extensions to markdown extractor."""
        f = tmp_path / "notes.txt"
        f.write_text("Plain text notes.", encoding="utf-8")
        result = detect_and_extract(str(f))
        assert "Plain text notes." in result
