"""Provider-agnostic LLM access: Gemini (REST) + an offline deterministic stub."""

from __future__ import annotations

import json
import os
import re
import time
from typing import Any, Protocol

import requests

GEMINI_ENDPOINT = (
    "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
)
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"


class LLMError(RuntimeError):
    pass


class Provider(Protocol):
    name: str

    def generate(
        self, system: str, user: str, schema: dict[str, Any], meta: dict[str, Any]
    ) -> dict[str, Any]: ...


def get_api_key(explicit: str | None = None) -> str | None:
    return (
        explicit
        or os.environ.get("GEMINI_API_KEY")
        or os.environ.get("GOOGLE_API_KEY")
    )


class GeminiProvider:
    name = "gemini"

    def __init__(self, api_key: str, model: str = DEFAULT_GEMINI_MODEL):
        self.api_key = api_key
        self.model = model

    def generate(
        self, system: str, user: str, schema: dict[str, Any], meta: dict[str, Any]
    ) -> dict[str, Any]:
        url = GEMINI_ENDPOINT.format(model=self.model)
        body = {
            "system_instruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": schema,
                "temperature": 0.95,
                "maxOutputTokens": 8192,
            },
        }
        last: Exception | None = None
        for attempt in range(3):
            try:
                r = requests.post(
                    url,
                    params={"key": self.api_key},
                    json=body,
                    timeout=90,
                )
            except requests.RequestException as e:
                last = e
                time.sleep(2**attempt)
                continue
            if r.status_code in (429, 500, 503):
                last = LLMError(f"Gemini {r.status_code}: {r.text[:200]}")
                time.sleep(2**attempt)
                continue
            if r.status_code == 400 and "API_KEY" in r.text:
                raise LLMError("Gemini rejected the API key (400). Check GEMINI_API_KEY.")
            if r.status_code == 403:
                raise LLMError("Gemini 403: key lacks access or is invalid.")
            if not r.ok:
                raise LLMError(f"Gemini error {r.status_code}: {r.text[:300]}")
            data = r.json()
            try:
                text = data["candidates"][0]["content"]["parts"][0]["text"]
            except (KeyError, IndexError) as e:
                raise LLMError(f"Unexpected Gemini response: {json.dumps(data)[:300]}") from e
            try:
                return json.loads(text)
            except json.JSONDecodeError as e:
                # Salvage: extract the largest {...} block.
                m = re.search(r"\{.*\}", text, re.DOTALL)
                if m:
                    return json.loads(m.group(0))
                raise LLMError(f"Gemini did not return JSON: {text[:300]}") from e
        raise LLMError(f"Gemini failed after retries: {last}")


class StubProvider:
    """Deterministic, offline storyboard generator for testing the pipeline."""

    name = "stub"

    _NAMES = ["Pip", "Mo", "Bex", "Tato"]
    # Dialogue entries are "<char_id>:<line>" where id is 'a' or 'b'.
    _TEMPLATES = [
        ("establishing wide shot of the setting", "slow pan", []),
        ("{a} appears and reacts to a small problem", "push-in", ["a:Uh oh."]),
        ("{b} bursts in loudly", "whip pan", ["b:I got this!"]),
        ("{a} and {b} argue about what to do", "two-shot", ["a:Careful!", "b:Relax!"]),
        ("the problem gets comically worse", "shake", []),
        ("{b} has a silly idea", "low angle", ["b:Trust me."]),
        ("{a} and {b} team up to fix it", "tracking", []),
        ("it works in an unexpected way", "wide", ["a:...it worked?"]),
        ("{a} and {b} share a quiet happy beat", "slow push-out", ["b:Not bad."]),
        ("final gag and title card", "static", []),
    ]

    def generate(
        self, system: str, user: str, schema: dict[str, Any], meta: dict[str, Any]
    ) -> dict[str, Any]:
        premise = meta.get("premise", "a small adventure")
        style = meta.get("style") or "flat 2D cartoon, thick outlines, bold flat colors"
        n_shots = int(meta.get("n_shots", 9))

        subjects = [s.strip() for s in re.split(r"\band\b|,", premise) if s.strip()]
        subjects = subjects[:2] or ["a curious hero"]
        while len(subjects) < 2:
            subjects.append("a loyal sidekick")

        chars = []
        for i, subj in enumerate(subjects[:2]):
            cid = "a" if i == 0 else "b"
            name = self._NAMES[i]
            phrase = re.sub(r"^(a|an|the)\s+", "", subj).strip()
            chars.append(
                {
                    "id": cid,
                    "name": name,
                    "look": f"{phrase}, simple flat 2D cartoon design, thick outlines, big expressive eyes",
                    "voice": "soft" if i == 0 else "loud",
                    "palette": "teal and cream" if i == 0 else "orange and brown",
                }
            )

        words = re.findall(r"[A-Za-z]+", premise)
        title = " ".join(words[:3]).title() if words else "Little Toon"

        anchors = {c["id"]: c["look"].split(",")[0] for c in chars}
        shots = []
        for i in range(n_shots):
            action_t, camera, dlg_t = self._TEMPLATES[i % len(self._TEMPLATES)]
            action = action_t.format(a=chars[0]["name"], b=chars[1]["name"])
            who_anchor = anchors["a"] if "{a}" in action_t else anchors["b"]
            image_prompt = (
                f"{action}; featuring {who_anchor}; "
                f"setting inspired by: {premise}; {style}"
            )
            dialogue = []
            for d in dlg_t:
                cid, line = d.split(":", 1)
                dialogue.append({"who": cid, "line": line})
            shots.append(
                {
                    "n": i + 1,
                    "location": f"scene {i + 1}",
                    "action": action,
                    "image_prompt": image_prompt,
                    "camera": camera,
                    "seconds": 4,
                    "dialogue": dialogue,
                }
            )

        return {
            "title": title,
            "logline": f"A tiny story about {premise}.",
            "style": style,
            "characters": chars,
            "shots": shots,
        }


def choose_provider(
    *, provider: str | None, api_key: str | None, model: str | None
) -> tuple[Provider, str | None]:
    """Return (provider, notice). 'auto' uses gemini if a key exists, else stub."""
    key = get_api_key(api_key)
    want = (provider or "auto").lower()
    if want == "gemini" or (want == "auto" and key):
        if not key:
            raise LLMError(
                "No API key. Set GEMINI_API_KEY (free at aistudio.google.com) "
                "or use --provider stub."
            )
        return GeminiProvider(key, model or DEFAULT_GEMINI_MODEL), None
    notice = None
    if want == "auto":
        notice = "No GEMINI_API_KEY found - using offline stub. Set a key for real generation."
    return StubProvider(), notice
