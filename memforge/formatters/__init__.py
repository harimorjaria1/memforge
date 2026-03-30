"""Formatter registry."""

from __future__ import annotations

from memforge.summariser import MemoryData
from memforge.formatters.claude_md import format as format_claude
from memforge.formatters.cursor import format as format_cursor
from memforge.formatters.gpt import format as format_gpt


def format_memory(memory: MemoryData, fmt: str) -> str:
    """Route to the correct formatter."""
    if fmt == "claude":
        return format_claude(memory)
    if fmt == "cursor":
        return format_cursor(memory)
    if fmt == "gpt":
        return format_gpt(memory)
    raise ValueError(f"Unknown format: {fmt!r}")
