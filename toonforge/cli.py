"""toonforge CLI."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import click

from . import __version__
from .llm import LLMError, choose_provider
from .story_brain import generate_storyboard

EXAMPLES_DIR = Path(__file__).resolve().parent.parent / "examples"


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:50] or "storyboard"


@click.group()
@click.version_option(__version__)
def main() -> None:
    """toonforge - automated cartoon pipeline (Stage 1: Story Brain)."""


@main.command()
@click.argument("premise", required=True)
@click.option("--details", default="", help="Extra context, tone, setting.")
@click.option("--shots", "n_shots", type=int, default=9, help="Target shot count.")
@click.option("--style", default="", help="Visual style override.")
@click.option("--provider", type=click.Choice(["auto", "gemini", "stub"]), default="auto")
@click.option("--model", default=None, help="Gemini model id.")
@click.option("--out", default=None, help="Output JSON path.")
@click.option("--print", "do_print", is_flag=True, help="Print a readable shot list.")
def story(
    premise: str,
    details: str,
    n_shots: int,
    style: str,
    provider: str,
    model: str | None,
    out: str | None,
    do_print: bool,
) -> None:
    """Generate a storyboard from a PREMISE."""
    try:
        prov, notice = choose_provider(provider=provider, api_key=None, model=model)
    except LLMError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)
    if notice:
        click.echo(f"[note] {notice}", err=True)

    click.echo(f"Story Brain ({prov.name}): generating {n_shots} shots...", err=True)
    try:
        sb, warnings = generate_storyboard(
            premise,
            provider=prov,
            details=details,
            style=style,
            n_shots=n_shots,
        )
    except LLMError as e:
        click.echo(f"LLM error: {e}", err=True)
        sys.exit(2)
    except ValueError as e:
        click.echo(f"Error: {e}", err=True)
        sys.exit(1)

    out_path = Path(out) if out else EXAMPLES_DIR / f"{_slug(sb.title)}.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(sb.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

    for w in warnings:
        click.echo(f"[warn] {w}", err=True)

    click.echo(
        f"\n{sb.title}  -  {len(sb.shots)} shots, "
        f"{len(sb.characters)} characters, ~{sb.total_seconds:.0f}s"
    )
    click.echo(f"Saved: {out_path}")

    if do_print:
        click.echo(f"\nLogline: {sb.logline}")
        click.echo(f"Style: {sb.style}\n")
        for c in sb.characters:
            click.echo(f"  @{c.id} {c.name}: {c.look}")
        click.echo("")
        for s in sb.shots:
            click.echo(f"  [{s.n}] ({s.seconds:.0f}s, {s.camera}) {s.action}")
            for ln in s.dialogue:
                click.echo(f'        {ln.who}: "{ln.line}"')


if __name__ == "__main__":
    main()
