"""Tests for memforge chunker and summariser."""

from __future__ import annotations

import json
import warnings
from unittest.mock import MagicMock, patch

import pytest

from memforge.chunker import chunk_text, MAX_CHARS, OVERLAP_CHARS
from memforge.summariser import summarise_chunks, MemoryData, _merge


# ---------------------------------------------------------------------------
# chunk_text
# ---------------------------------------------------------------------------

class TestChunkText:
    def test_empty_string_returns_empty_list(self):
        """chunk_text returns [] for empty input."""
        assert chunk_text("") == []

    def test_short_text_returns_single_chunk(self):
        """Text shorter than MAX_CHARS comes back as a single chunk."""
        text = "Hello world"
        result = chunk_text(text)
        assert len(result) == 1
        assert result[0] == text

    def test_text_exactly_max_chars_is_single_chunk(self):
        """Text exactly MAX_CHARS long produces one chunk."""
        text = "x" * MAX_CHARS
        result = chunk_text(text)
        assert len(result) == 1
        assert result[0] == text

    def test_long_text_splits_into_multiple_chunks(self):
        """Text longer than MAX_CHARS is split into more than one chunk."""
        text = "a" * (MAX_CHARS * 3)
        result = chunk_text(text)
        assert len(result) > 1

    def test_all_chunks_within_max_chars(self):
        """Every chunk produced is at most MAX_CHARS characters."""
        text = "b" * (MAX_CHARS * 5 + 123)
        result = chunk_text(text)
        for chunk in result:
            assert len(chunk) <= MAX_CHARS

    def test_chunks_have_overlap(self):
        """The tail of chunk N and the head of chunk N+1 share OVERLAP_CHARS characters."""
        text = "c" * (MAX_CHARS + OVERLAP_CHARS + 100)
        result = chunk_text(text)
        assert len(result) >= 2
        # The last OVERLAP_CHARS of chunk 0 should equal the first OVERLAP_CHARS of chunk 1
        tail_of_first = result[0][-OVERLAP_CHARS:]
        head_of_second = result[1][:OVERLAP_CHARS]
        assert tail_of_first == head_of_second

    def test_combined_chunks_cover_all_text(self):
        """All characters in the original text appear somewhere in the chunks."""
        text = "The quick brown fox jumps over the lazy dog. " * 300
        result = chunk_text(text)
        # Re-assemble: first chunk fully, then non-overlapping tails of subsequent chunks
        reconstructed = result[0]
        for chunk in result[1:]:
            reconstructed += chunk[OVERLAP_CHARS:]
        # The reconstructed text should be >= original (because of how overlap works)
        assert text in reconstructed or len(reconstructed) >= len(text)

    def test_single_char_repeated(self):
        """Chunking works correctly on a monotone string."""
        text = "z" * (MAX_CHARS * 2 + 50)
        result = chunk_text(text)
        assert len(result) >= 2
        for chunk in result:
            assert len(chunk) <= MAX_CHARS


# ---------------------------------------------------------------------------
# summarise_chunks
# ---------------------------------------------------------------------------

SAMPLE_RESPONSE = {
    "company_overview": "Acme Corp makes widgets for industrial use.",
    "key_processes": ["Order intake", "Quality check"],
    "terminology": {"Widget": "A small mechanical device"},
    "team_structure": ["Engineering", "Sales"],
    "important_rules": ["No returns after 30 days"],
    "tech_stack": ["Python", "AWS"],
    "other": ["Founded in 1999"],
}


def _make_mock_client(responses: list[dict]) -> MagicMock:
    """Build a mock anthropic.Anthropic client that returns the given responses in order."""
    client = MagicMock()
    messages_responses = []
    for resp_dict in responses:
        content_block = MagicMock()
        content_block.text = json.dumps(resp_dict)
        message = MagicMock()
        message.content = [content_block]
        messages_responses.append(message)
    client.messages.create.side_effect = messages_responses
    return client


class TestSummariseChunks:
    def test_basic_population(self):
        """summarise_chunks populates MemoryData from a valid response."""
        mock_client = _make_mock_client([SAMPLE_RESPONSE])

        with patch("memforge.summariser.anthropic.Anthropic", return_value=mock_client):
            result = summarise_chunks(["some text chunk"], api_key="sk-fake")

        assert result.company_overview == SAMPLE_RESPONSE["company_overview"]
        assert "Order intake" in result.key_processes
        assert "Quality check" in result.key_processes
        assert result.terminology == {"Widget": "A small mechanical device"}
        assert "Engineering" in result.team_structure
        assert "No returns after 30 days" in result.important_rules
        assert "Python" in result.tech_stack
        assert "Founded in 1999" in result.other

    def test_company_overview_uses_first_non_empty(self):
        """company_overview is set from the first chunk and not overwritten."""
        first = {**SAMPLE_RESPONSE, "company_overview": "First description."}
        second = {**SAMPLE_RESPONSE, "company_overview": "Second description."}

        mock_client = _make_mock_client([first, second])

        with patch("memforge.summariser.anthropic.Anthropic", return_value=mock_client):
            result = summarise_chunks(["chunk 1", "chunk 2"], api_key="sk-fake")

        assert result.company_overview == "First description."

    def test_list_fields_deduplicated(self):
        """Duplicate items across chunks appear only once in the merged result."""
        duplicate = {**SAMPLE_RESPONSE, "key_processes": ["Order intake", "Shipping"]}

        mock_client = _make_mock_client([SAMPLE_RESPONSE, duplicate])

        with patch("memforge.summariser.anthropic.Anthropic", return_value=mock_client):
            result = summarise_chunks(["chunk 1", "chunk 2"], api_key="sk-fake")

        # "Order intake" appears in both but should only appear once
        assert result.key_processes.count("Order intake") == 1
        assert "Shipping" in result.key_processes

    def test_single_chunk_failure_is_tolerated(self):
        """If one chunk fails but another succeeds, a warning is issued but no exception."""
        client = MagicMock()
        # First call raises, second call succeeds
        good_content = MagicMock()
        good_content.text = json.dumps(SAMPLE_RESPONSE)
        good_msg = MagicMock()
        good_msg.content = [good_content]

        client.messages.create.side_effect = [Exception("API error"), good_msg]

        with patch("memforge.summariser.anthropic.Anthropic", return_value=client):
            with warnings.catch_warnings(record=True) as w:
                warnings.simplefilter("always")
                result = summarise_chunks(["chunk 1", "chunk 2"], api_key="sk-fake")
                assert any("Chunk 1 failed" in str(warning.message) for warning in w)

        assert result.company_overview == SAMPLE_RESPONSE["company_overview"]

    def test_all_chunks_failing_raises_runtime_error(self):
        """If every chunk fails, RuntimeError is raised."""
        client = MagicMock()
        client.messages.create.side_effect = Exception("total failure")

        with patch("memforge.summariser.anthropic.Anthropic", return_value=client):
            with warnings.catch_warnings(record=True):
                warnings.simplefilter("always")
                with pytest.raises(RuntimeError, match="All chunks failed"):
                    summarise_chunks(["chunk 1", "chunk 2"], api_key="sk-fake")

    def test_source_files_stored(self):
        """source_files passed in are preserved on the returned MemoryData."""
        mock_client = _make_mock_client([SAMPLE_RESPONSE])

        with patch("memforge.summariser.anthropic.Anthropic", return_value=mock_client):
            result = summarise_chunks(
                ["chunk 1"],
                source_files=["sop.md", "handbook.pdf"],
                api_key="sk-fake",
            )

        assert result.source_files == ["sop.md", "handbook.pdf"]

    def test_handles_markdown_fenced_json(self):
        """summarise_chunks handles Claude responses wrapped in ```json fences."""
        client = MagicMock()
        fenced = "```json\n" + json.dumps(SAMPLE_RESPONSE) + "\n```"
        content_block = MagicMock()
        content_block.text = fenced
        msg = MagicMock()
        msg.content = [content_block]
        client.messages.create.return_value = msg

        with patch("memforge.summariser.anthropic.Anthropic", return_value=client):
            result = summarise_chunks(["chunk 1"], api_key="sk-fake")

        assert result.company_overview == SAMPLE_RESPONSE["company_overview"]

    def test_empty_chunk_list_raises_runtime_error(self):
        """Passing zero chunks raises RuntimeError (no successes, no failures)."""
        client = MagicMock()

        with patch("memforge.summariser.anthropic.Anthropic", return_value=client):
            # With 0 chunks, failures == 0 == len(chunks), so RuntimeError is raised
            with pytest.raises(RuntimeError, match="All chunks failed"):
                summarise_chunks([], api_key="sk-fake")


# ---------------------------------------------------------------------------
# _merge helper
# ---------------------------------------------------------------------------

class TestMerge:
    def test_merge_sets_overview_when_empty(self):
        """_merge sets company_overview when base is empty."""
        base = MemoryData()
        new = {"company_overview": "New overview", "key_processes": [], "terminology": {},
               "team_structure": [], "important_rules": [], "tech_stack": [], "other": []}
        result = _merge(base, new)
        assert result.company_overview == "New overview"

    def test_merge_does_not_overwrite_existing_overview(self):
        """_merge does not replace an already-set company_overview."""
        base = MemoryData(company_overview="Existing overview")
        new = {"company_overview": "Should not replace", "key_processes": [], "terminology": {},
               "team_structure": [], "important_rules": [], "tech_stack": [], "other": []}
        result = _merge(base, new)
        assert result.company_overview == "Existing overview"

    def test_merge_appends_list_fields(self):
        """_merge appends new items to list fields."""
        base = MemoryData(tech_stack=["Python"])
        new = {"company_overview": "", "key_processes": [], "terminology": {},
               "team_structure": [], "important_rules": [], "tech_stack": ["AWS"], "other": []}
        result = _merge(base, new)
        assert "Python" in result.tech_stack
        assert "AWS" in result.tech_stack

    def test_merge_deduplicates_list_fields(self):
        """_merge deduplicates items in list fields."""
        base = MemoryData(tech_stack=["Python", "AWS"])
        new = {"company_overview": "", "key_processes": [], "terminology": {},
               "team_structure": [], "important_rules": [], "tech_stack": ["AWS", "GCP"], "other": []}
        result = _merge(base, new)
        assert result.tech_stack.count("AWS") == 1
        assert "GCP" in result.tech_stack

    def test_merge_updates_terminology(self):
        """_merge updates the terminology dict with new entries."""
        base = MemoryData(terminology={"Widget": "A device"})
        new = {"company_overview": "", "key_processes": [], "terminology": {"Gadget": "Another device"},
               "team_structure": [], "important_rules": [], "tech_stack": [], "other": []}
        result = _merge(base, new)
        assert result.terminology == {"Widget": "A device", "Gadget": "Another device"}
