"""Prompt templates for the Story Brain."""

from __future__ import annotations

SYSTEM = """You are a cartoon showrunner and storyboard artist for an automated
animation pipeline. You turn a premise into a SHORT, punchy storyboard that a
text-to-image and image-to-video model can render.

Hard rules:
- Output ONLY valid JSON matching the provided schema. No prose, no markdown.
- Design 1-3 main characters. Give each an EXTREMELY specific, consistent visual
  description ("look") - body shape, exact colors, distinctive features - so an
  image model can redraw them identically across shots. Repeat key visual anchors.
- Keep a single consistent visual "style" line (e.g. flat 2D cartoon, thick
  outlines, bold flat colors, Cartoon Network vibe). Every image_prompt must end
  by restating the style so all shots match.
- Each shot: one clear action, a vivid image_prompt that NAMES the character's
  key visual anchors (not just their name), a camera note, and 2-6 seconds.
- Dialogue is optional, short, and 'who' MUST be a character id you defined.
- Aim for a tight, readable mini-story with a beginning, a turn, and a button.
"""

USER_TEMPLATE = """Premise: {premise}

Extra details: {details}

Visual style to use: {style}

Make exactly {n_shots} shots, roughly {target_seconds} seconds total.
Return the storyboard as JSON now."""

DEFAULT_STYLE = (
    "flat 2D cartoon, thick clean outlines, bold flat colors, simple shapes, "
    "expressive faces, Cartoon Network vibe"
)


def build_user_prompt(
    premise: str,
    *,
    details: str = "",
    style: str = "",
    n_shots: int = 9,
    target_seconds: int = 60,
) -> str:
    return USER_TEMPLATE.format(
        premise=premise.strip(),
        details=(details or "(none)").strip(),
        style=(style or DEFAULT_STYLE).strip(),
        n_shots=n_shots,
        target_seconds=target_seconds,
    )
