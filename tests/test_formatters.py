"""Tests for memforge formatters."""

from __future__ import annotations

import pytest

from memforge.summariser import MemoryData
from memforge.formatters.claude_md import format as format_claude
from memforge.formatters.cursor import format as format_cursor
from memforge.formatters.gpt import format as format_gpt
from memforge.formatters import format_memory


def _sample_memory() -> MemoryData:
    return MemoryData(
        company_overview="Threadly is an e-commerce platform for vintage clothing.",
        key_processes=["Order fulfilment", "Return processing", "Inventory grading"],
        terminology={"SKU": "Stock Keeping Unit", "RMA": "Return Merchandise Authorisation"},
        team_structure=["Founder & CEO", "Head of Fulfilment", "Customer Success Lead"],
        important_rules=["All orders dispatched within 2 business days", "No returns after 14 days"],
        tech_stack=["Shopify", "ShipStation", "Airtable", "Slack"],
        other=["Founded in 2021", "Operates in UK and US markets"],
        source_files=["sample_sop.md"],
    )


# ---------------------------------------------------------------------------
# claude_md formatter
# ---------------------------------------------------------------------------

class TestFormatClaude:
    def test_contains_header(self):
        """Output starts with the Company Memory H1 header."""
        memory = _sample_memory()
        result = format_claude(memory)
        assert "# Company Memory" in result

    def test_contains_overview(self):
        """Company overview text appears in the output."""
        memory = _sample_memory()
        result = format_claude(memory)
        assert "Threadly is an e-commerce platform for vintage clothing." in result

    def test_key_processes_as_bullets(self):
        """Key processes appear as Markdown bullet points."""
        memory = _sample_memory()
        result = format_claude(memory)
        assert "- Order fulfilment" in result
        assert "- Return processing" in result
        assert "- Inventory grading" in result

    def test_terminology_as_bold_definition_pairs(self):
        """Terminology entries appear as **term**: definition pairs."""
        memory = _sample_memory()
        result = format_claude(memory)
        assert "**SKU**: Stock Keeping Unit" in result
        assert "**RMA**: Return Merchandise Authorisation" in result

    def test_tech_stack_as_bullets(self):
        """Tech stack items appear as bullet points."""
        memory = _sample_memory()
        result = format_claude(memory)
        assert "- Shopify" in result
        assert "- ShipStation" in result

    def test_important_rules_as_bullets(self):
        """Important rules appear as bullet points."""
        memory = _sample_memory()
        result = format_claude(memory)
        assert "- All orders dispatched within 2 business days" in result

    def test_source_files_in_header(self):
        """Source file names appear in the auto-generated header."""
        memory = _sample_memory()
        result = format_claude(memory)
        assert "sample_sop.md" in result

    def test_empty_key_processes_shows_none_identified(self):
        """Empty key_processes list results in '_None identified._'."""
        memory = MemoryData(company_overview="A company.")
        result = format_claude(memory)
        assert "_None identified._" in result

    def test_empty_terminology_shows_none_identified(self):
        """Empty terminology dict results in '_None identified._'."""
        memory = MemoryData(company_overview="A company.")
        result = format_claude(memory)
        assert "_None identified._" in result

    def test_empty_overview_shows_fallback(self):
        """No company_overview shows the fallback text."""
        memory = MemoryData()
        result = format_claude(memory)
        assert "_Not identified._" in result

    def test_multiple_source_files_joined(self):
        """Multiple source files are comma-separated in the output."""
        memory = MemoryData(source_files=["file_a.pdf", "file_b.docx"])
        result = format_claude(memory)
        assert "file_a.pdf, file_b.docx" in result

    def test_no_source_files_shows_unknown(self):
        """No source files shows 'unknown' in the output."""
        memory = MemoryData()
        result = format_claude(memory)
        assert "unknown" in result


# ---------------------------------------------------------------------------
# cursor formatter
# ---------------------------------------------------------------------------

class TestFormatCursor:
    def test_contains_cursor_rules_header(self):
        """Output contains the Cursor Rules header."""
        memory = _sample_memory()
        result = format_cursor(memory)
        assert "# Cursor Rules" in result

    def test_contains_overview(self):
        """Company overview appears in the cursor output."""
        memory = _sample_memory()
        result = format_cursor(memory)
        assert "Threadly is an e-commerce platform for vintage clothing." in result

    def test_important_rules_appear(self):
        """Important rules appear as bullet points."""
        memory = _sample_memory()
        result = format_cursor(memory)
        assert "- All orders dispatched within 2 business days" in result
        assert "- No returns after 14 days" in result

    def test_tech_stack_appears(self):
        """Tech stack items appear as bullet points."""
        memory = _sample_memory()
        result = format_cursor(memory)
        assert "- Shopify" in result
        assert "- Airtable" in result

    def test_terminology_appears_without_bold(self):
        """Terminology in cursor format does not use bold markdown."""
        memory = _sample_memory()
        result = format_cursor(memory)
        assert "SKU: Stock Keeping Unit" in result
        # Cursor format uses plain text, not bold
        assert "**SKU**" not in result

    def test_key_processes_appear(self):
        """Key processes appear in the cursor output."""
        memory = _sample_memory()
        result = format_cursor(memory)
        assert "- Order fulfilment" in result

    def test_empty_rules_shows_none_identified(self):
        """Empty important_rules shows '- None identified.'."""
        memory = MemoryData(company_overview="A company.")
        result = format_cursor(memory)
        assert "- None identified." in result

    def test_empty_tech_stack_shows_none_identified(self):
        """Empty tech_stack shows '- None identified.'."""
        memory = MemoryData()
        result = format_cursor(memory)
        assert "- None identified." in result


# ---------------------------------------------------------------------------
# gpt formatter
# ---------------------------------------------------------------------------

class TestFormatGpt:
    def test_no_markdown_headers(self):
        """GPT output contains no H1/H2/H3 markdown headers."""
        memory = _sample_memory()
        result = format_gpt(memory)
        assert "## " not in result
        assert "# " not in result

    def test_overview_in_output(self):
        """The company overview text appears in the GPT output."""
        memory = _sample_memory()
        result = format_gpt(memory)
        assert "Threadly is an e-commerce platform for vintage clothing." in result

    def test_tech_stack_in_prose(self):
        """Tech stack items appear in prose form."""
        memory = _sample_memory()
        result = format_gpt(memory)
        assert "Shopify" in result
        assert "ShipStation" in result
        assert "technology stack includes" in result.lower()

    def test_output_has_multiple_paragraphs(self):
        """Output contains multiple paragraphs separated by double newlines."""
        memory = _sample_memory()
        result = format_gpt(memory)
        paragraphs = [p for p in result.split("\n\n") if p.strip()]
        assert len(paragraphs) >= 2

    def test_key_processes_in_prose(self):
        """Key processes appear in prose form."""
        memory = _sample_memory()
        result = format_gpt(memory)
        assert "Order fulfilment" in result
        assert "Key processes include" in result

    def test_important_rules_in_prose(self):
        """Important rules appear in prose form."""
        memory = _sample_memory()
        result = format_gpt(memory)
        assert "All orders dispatched within 2 business days" in result

    def test_terminology_in_prose(self):
        """Terminology appears in parenthetical prose form."""
        memory = _sample_memory()
        result = format_gpt(memory)
        assert "SKU" in result
        assert "Stock Keeping Unit" in result

    def test_empty_memory_returns_fallback(self):
        """MemoryData with no fields returns sensible fallback text."""
        memory = MemoryData()
        result = format_gpt(memory)
        assert "not fully captured" in result.lower() or len(result) > 0

    def test_other_facts_included(self):
        """Other facts from memory appear in the GPT output."""
        memory = _sample_memory()
        result = format_gpt(memory)
        assert "Founded in 2021" in result


# ---------------------------------------------------------------------------
# format_memory dispatch
# ---------------------------------------------------------------------------

class TestFormatMemoryDispatch:
    def test_claude_format_routes_to_claude_formatter(self):
        """format_memory('claude', ...) calls the claude_md formatter."""
        memory = _sample_memory()
        result = format_memory(memory, "claude")
        assert "# Company Memory" in result

    def test_cursor_format_routes_to_cursor_formatter(self):
        """format_memory('cursor', ...) calls the cursor formatter."""
        memory = _sample_memory()
        result = format_memory(memory, "cursor")
        assert "# Cursor Rules" in result

    def test_gpt_format_routes_to_gpt_formatter(self):
        """format_memory('gpt', ...) calls the gpt formatter."""
        memory = _sample_memory()
        result = format_memory(memory, "gpt")
        # GPT format is prose, no H1 headers
        assert "# Company Memory" not in result
        assert "# Cursor Rules" not in result
        assert "Threadly" in result

    def test_unknown_format_raises_value_error(self):
        """format_memory raises ValueError for unknown format strings."""
        memory = _sample_memory()
        with pytest.raises(ValueError, match="Unknown format"):
            format_memory(memory, "notion")

    def test_unknown_format_error_message_includes_format_name(self):
        """ValueError message includes the invalid format name."""
        memory = _sample_memory()
        with pytest.raises(ValueError, match="obsidian"):
            format_memory(memory, "obsidian")
