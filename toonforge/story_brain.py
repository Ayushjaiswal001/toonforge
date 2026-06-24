"""Orchestrates: premise -> LLM -> validated Storyboard."""

from __future__ import annotations

from . import prompts
from .llm import Provider
from .schema import RESPONSE_SCHEMA, Storyboard, storyboard_from_dict
from .validate import normalize


def generate_storyboard(
    premise: str,
    *,
    provider: Provider,
    details: str = "",
    style: str = "",
    n_shots: int = 9,
    target_seconds: int = 60,
) -> tuple[Storyboard, list[str]]:
    """Generate and normalize a storyboard. Returns (storyboard, warnings)."""
    if not premise or not premise.strip():
        raise ValueError("premise is required")

    user = prompts.build_user_prompt(
        premise,
        details=details,
        style=style,
        n_shots=n_shots,
        target_seconds=target_seconds,
    )
    meta = {
        "premise": premise,
        "details": details,
        "style": style or prompts.DEFAULT_STYLE,
        "n_shots": n_shots,
        "target_seconds": target_seconds,
    }
    raw = provider.generate(prompts.SYSTEM, user, RESPONSE_SCHEMA, meta)
    sb = storyboard_from_dict(raw)
    sb, warnings = normalize(sb)
    return sb, warnings
