"""CLI entry point for memforge."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Annotated, Optional

import typer
from rich.console import Console
from rich.progress import Progress, SpinnerColumn, TextColumn

from memforge.extractors import detect_and_extract
from memforge.chunker import chunk_text
from memforge.summariser import summarise_chunks
from memforge.formatters import format_memory

app = typer.Typer(
    name="memforge",
    help="Convert business documents into structured AI memory files.",
    add_completion=False,
)
console = Console()
err_console = Console(stderr=True)


@app.command()
def convert(
    inputs: Annotated[list[str], typer.Argument(help="Input files or URLs to process")],
    format: Annotated[str, typer.Option("--format", "-f", help="Output format: claude, cursor, gpt, or all")] = "claude",
    output: Annotated[Optional[str], typer.Option("--output", "-o", help="Output file path")] = None,
    api_key: Annotated[Optional[str], typer.Option("--api-key", help="Anthropic API key")] = None,
    verbose: Annotated[bool, typer.Option("--verbose", "-v", help="Enable verbose output")] = False,
) -> None:
    """Convert documents into structured AI memory files."""
    # Resolve API key
    resolved_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
    if not resolved_key:
        err_console.print("[bold red]Error:[/bold red] ANTHROPIC_API_KEY is not set. Pass --api-key or set the environment variable.")
        raise typer.Exit(code=1)

    valid_formats = {"claude", "cursor", "gpt", "all"}
    if format not in valid_formats:
        err_console.print(f"[bold red]Error:[/bold red] Invalid format '{format}'. Choose from: {', '.join(sorted(valid_formats))}")
        raise typer.Exit(code=1)

    all_text: list[tuple[str, str]] = []  # (source, text)

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        for source in inputs:
            task = progress.add_task(f"Extracting [cyan]{source}[/cyan]...", total=None)
            try:
                text = detect_and_extract(source)
                all_text.append((source, text))
                if verbose:
                    console.print(f"  [green]✓[/green] Extracted {len(text)} chars from {source}")
            except FileNotFoundError:
                err_console.print(f"[yellow]Warning:[/yellow] File not found, skipping: {source}")
            except Exception as exc:
                err_console.print(f"[yellow]Warning:[/yellow] Failed to extract {source}: {exc}")
            finally:
                progress.remove_task(task)

    if not all_text:
        err_console.print("[bold red]Error:[/bold red] No content could be extracted from the provided inputs.")
        raise typer.Exit(code=1)

    combined_text = "\n\n".join(text for _, text in all_text)
    source_files = [src for src, _ in all_text]

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task("Chunking text...", total=None)
        chunks = chunk_text(combined_text)
        progress.remove_task(task)

    if verbose:
        console.print(f"  [green]✓[/green] Split into {len(chunks)} chunk(s)")

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), console=console) as progress:
        task = progress.add_task(f"Summarising {len(chunks)} chunk(s) with Claude...", total=None)
        try:
            memory = summarise_chunks(chunks, source_files=source_files, api_key=resolved_key, verbose=verbose)
        except RuntimeError as exc:
            err_console.print(f"[bold red]Error:[/bold red] {exc}")
            raise typer.Exit(code=1)
        finally:
            progress.remove_task(task)

    formats_to_run = ["claude", "cursor", "gpt"] if format == "all" else [format]

    for fmt in formats_to_run:
        content = format_memory(memory, fmt)

        if output:
            out_path = Path(output)
        elif format == "all":
            default_names = {"claude": "CLAUDE.md", "cursor": ".cursorrules", "gpt": "gpt_memory.txt"}
            out_path = Path(default_names[fmt])
        else:
            default_names = {"claude": "CLAUDE.md", "cursor": ".cursorrules", "gpt": "gpt_memory.txt"}
            out_path = Path(default_names[fmt])

        if format == "all" and not output:
            out_path.write_text(content, encoding="utf-8")
            console.print(f"[green]✓[/green] Wrote [bold]{fmt}[/bold] memory to [cyan]{out_path}[/cyan]")
        elif format != "all":
            out_path.write_text(content, encoding="utf-8")
            console.print(f"[green]✓[/green] Wrote [bold]{fmt}[/bold] memory to [cyan]{out_path}[/cyan]")
        else:
            out_path.write_text(content, encoding="utf-8")
            console.print(f"[green]✓[/green] Wrote [bold]{fmt}[/bold] memory to [cyan]{out_path}[/cyan]")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
