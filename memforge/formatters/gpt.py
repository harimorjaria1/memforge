"""Formatter for ChatGPT custom instructions output (flowing prose)."""

from __future__ import annotations

from memforge.summariser import MemoryData


def format(memory: MemoryData) -> str:
    """Generate flowing prose paragraphs suitable for ChatGPT custom instructions."""
    paragraphs: list[str] = []

    # Paragraph 1: What the company does
    overview = memory.company_overview or "This company's details were not fully captured."
    paragraphs.append(overview)

    # Paragraph 2: How they work (processes + team)
    parts: list[str] = []
    if memory.key_processes:
        parts.append("Key processes include: " + "; ".join(memory.key_processes) + ".")
    if memory.team_structure:
        parts.append("The team consists of: " + ", ".join(memory.team_structure) + ".")
    if parts:
        paragraphs.append(" ".join(parts))

    # Paragraph 3: Tech stack
    if memory.tech_stack:
        paragraphs.append(
            "The technology stack includes: " + ", ".join(memory.tech_stack) + "."
        )

    # Paragraph 4: Rules and constraints
    if memory.important_rules:
        paragraphs.append(
            "Important rules and constraints: " + " ".join(memory.important_rules)
        )

    # Paragraph 5: Terminology and other facts
    extra: list[str] = []
    if memory.terminology:
        terms = "; ".join(f"{k} ({v})" for k, v in memory.terminology.items())
        extra.append(f"Key terminology: {terms}.")
    if memory.other:
        extra.append(" ".join(memory.other))
    if extra:
        paragraphs.append(" ".join(extra))

    return "\n\n".join(paragraphs)
