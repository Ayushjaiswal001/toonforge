"""Storyboard data model + JSON schema for LLM structured output."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any


def slugify(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_") or "x"


@dataclass
class Line:
    who: str
    line: str

    def to_dict(self) -> dict[str, Any]:
        return {"who": self.who, "line": self.line}


@dataclass
class Character:
    id: str
    name: str
    look: str
    voice: str = "neutral"
    palette: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Shot:
    n: int
    location: str
    action: str
    image_prompt: str
    dialogue: list[Line] = field(default_factory=list)
    camera: str = "static"
    seconds: float = 4.0

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["dialogue"] = [ln.to_dict() for ln in self.dialogue]
        return d


@dataclass
class Storyboard:
    title: str
    logline: str
    style: str
    characters: list[Character] = field(default_factory=list)
    shots: list[Shot] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "logline": self.logline,
            "style": self.style,
            "characters": [c.to_dict() for c in self.characters],
            "shots": [s.to_dict() for s in self.shots],
        }

    @property
    def total_seconds(self) -> float:
        return sum(s.seconds for s in self.shots)


def storyboard_from_dict(data: dict[str, Any]) -> Storyboard:
    chars = [
        Character(
            id=slugify(c.get("id") or c.get("name", "")),
            name=c.get("name", c.get("id", "")),
            look=c.get("look", ""),
            voice=c.get("voice", "neutral"),
            palette=c.get("palette", ""),
        )
        for c in data.get("characters", [])
    ]
    shots = []
    for i, s in enumerate(data.get("shots", []), start=1):
        lines = [
            Line(who=slugify(ln.get("who", "")), line=ln.get("line", ""))
            for ln in s.get("dialogue", [])
            if ln.get("line")
        ]
        shots.append(
            Shot(
                n=int(s.get("n", i)),
                location=s.get("location", ""),
                action=s.get("action", ""),
                image_prompt=s.get("image_prompt", ""),
                dialogue=lines,
                camera=s.get("camera", "static"),
                seconds=float(s.get("seconds", 4.0)),
            )
        )
    return Storyboard(
        title=data.get("title", "Untitled"),
        logline=data.get("logline", ""),
        style=data.get("style", ""),
        characters=chars,
        shots=shots,
    )


# OpenAPI-subset schema for Gemini responseSchema (structured output).
RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "title": {"type": "string"},
        "logline": {"type": "string"},
        "style": {"type": "string"},
        "characters": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "name": {"type": "string"},
                    "look": {"type": "string"},
                    "voice": {"type": "string"},
                    "palette": {"type": "string"},
                },
                "required": ["id", "name", "look"],
            },
        },
        "shots": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "n": {"type": "integer"},
                    "location": {"type": "string"},
                    "action": {"type": "string"},
                    "image_prompt": {"type": "string"},
                    "camera": {"type": "string"},
                    "seconds": {"type": "number"},
                    "dialogue": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "who": {"type": "string"},
                                "line": {"type": "string"},
                            },
                            "required": ["who", "line"],
                        },
                    },
                },
                "required": ["n", "location", "action", "image_prompt"],
            },
        },
    },
    "required": ["title", "logline", "style", "characters", "shots"],
}
