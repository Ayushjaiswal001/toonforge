"""Validate and normalize a Storyboard before it goes downstream."""

from __future__ import annotations

from .schema import Shot, Storyboard

SECONDS_MIN = 2.0
SECONDS_MAX = 8.0


def normalize(sb: Storyboard) -> tuple[Storyboard, list[str]]:
    """Clean up a storyboard in place-ish. Returns (storyboard, warnings)."""
    warnings: list[str] = []

    if not sb.title.strip():
        sb.title = "Untitled"
    if not sb.style.strip():
        sb.style = "flat 2D cartoon, thick outlines, bold flat colors"
        warnings.append("style was empty; filled a default")

    # Unique character ids.
    seen: set[str] = set()
    for c in sb.characters:
        base = c.id or "char"
        cid = base
        k = 2
        while cid in seen:
            cid = f"{base}_{k}"
            k += 1
        c.id = cid
        seen.add(cid)
        if not c.look.strip():
            warnings.append(f"character '{c.id}' has no look description")

    valid_ids = {c.id for c in sb.characters}

    # Shots: renumber, clamp seconds, drop dangling dialogue refs.
    cleaned: list[Shot] = []
    for i, s in enumerate(sb.shots, start=1):
        s.n = i
        s.seconds = max(SECONDS_MIN, min(SECONDS_MAX, float(s.seconds or 4.0)))
        kept = []
        for ln in s.dialogue:
            if ln.who in valid_ids:
                kept.append(ln)
            else:
                warnings.append(
                    f"shot {i}: dialogue references unknown character "
                    f"'{ln.who}' (dropped)"
                )
        s.dialogue = kept
        if not s.action.strip():
            warnings.append(f"shot {i}: empty action")
        if not s.image_prompt.strip():
            # Fall back to the action so downstream image gen still has a prompt.
            s.image_prompt = s.action or sb.style
            warnings.append(f"shot {i}: image_prompt was empty; used action")
        cleaned.append(s)
    sb.shots = cleaned

    return sb, warnings


def is_renderable(sb: Storyboard) -> bool:
    """True if there's enough here to attempt the visual stages."""
    return bool(sb.characters) and bool(sb.shots) and all(
        s.image_prompt.strip() for s in sb.shots
    )
