"""Summariser — calls Claude to extract structured memory from text chunks."""

from __future__ import annotations

import json
import warnings
from dataclasses import dataclass, field

import anthropic

MODEL = "claude-opus-4-5"

SYSTEM_PROMPT = (
    "You are a business analyst extracting structured memory from company documents "
    "for use in AI coding assistants and chatbots. Extract only factual, reusable "
    "information. Be concise."
)

USER_PROMPT_TEMPLATE = """Extract the following categories from this document chunk. Return ONLY a JSON object with these exact keys:
{{
  "company_overview": "1-2 sentence summary of what the company/product does",
  "key_processes": ["list of important processes or workflows mentioned"],
  "terminology": {{"term": "definition"}},
  "team_structure": ["list of teams, roles, or contacts mentioned"],
  "important_rules": ["non-negotiable rules, policies, or constraints"],
  "tech_stack": ["technologies, tools, or platforms mentioned"],
  "other": ["any other important facts that don't fit above"]
}}
If a category has no relevant content, use an empty list or empty string.
Document chunk:
{chunk}"""


@dataclass
class MemoryData:
    company_overview: str = ""
    key_processes: list[str] = field(default_factory=list)
    terminology: dict[str, str] = field(default_factory=dict)
    team_structure: list[str] = field(default_factory=list)
    important_rules: list[str] = field(default_factory=list)
    tech_stack: list[str] = field(default_factory=list)
    other: list[str] = field(default_factory=list)
    source_files: list[str] = field(default_factory=list)


def _call_claude(chunk: str, client: anthropic.Anthropic) -> dict:
    """Call Claude for a single chunk and return a parsed dict."""
    message = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": USER_PROMPT_TEMPLATE.format(chunk=chunk)}],
    )
    raw = message.content[0].text.strip()
    # Strip markdown code fences if present
    if raw.startswith("```"):
        lines = raw.splitlines()
        raw = "\n".join(lines[1:-1] if lines[-1].strip() == "```" else lines[1:])
    return json.loads(raw)


def _merge(base: MemoryData, new: dict) -> MemoryData:
    """Merge a parsed chunk result into *base* MemoryData."""
    if not base.company_overview and new.get("company_overview"):
        base.company_overview = new["company_overview"]

    for list_field in ("key_processes", "team_structure", "important_rules", "tech_stack", "other"):
        existing = getattr(base, list_field)
        additions = new.get(list_field) or []
        merged = list(dict.fromkeys(existing + additions))  # deduplicate, preserve order
        setattr(base, list_field, merged)

    base.terminology.update(new.get("terminology") or {})
    return base


def summarise_chunks(
    chunks: list[str],
    *,
    source_files: list[str] | None = None,
    api_key: str | None = None,
    verbose: bool = False,
) -> MemoryData:
    """Summarise a list of text chunks and return merged MemoryData."""
    client = anthropic.Anthropic(api_key=api_key)
    memory = MemoryData(source_files=source_files or [])
    failures = 0

    for i, chunk in enumerate(chunks, start=1):
        try:
            result = _call_claude(chunk, client)
            memory = _merge(memory, result)
            if verbose:
                print(f"  Processed chunk {i}/{len(chunks)}")
        except Exception as exc:
            warnings.warn(f"Chunk {i} failed: {exc}", stacklevel=2)
            failures += 1

    if failures == len(chunks):
        raise RuntimeError("All chunks failed to process. Check your API key and network connection.")

    return memory
