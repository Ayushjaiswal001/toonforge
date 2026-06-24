# toonforge — Stage 1: Story Brain

**Date:** 2026-06-05
**Status:** In build
**Part of:** toonforge automated cartoon pipeline (Stage 1 of 7)

## Where this fits

```
prompt + details
   -> [Stage 1: STORY BRAIN]  <- this spec        (laptop, LLM API, free)
   -> storyboard.json (characters + shots + prompts + dialogue)
   -> Stage 2: character LoRA (consistency)        (free cloud GPU)
   -> Stage 3: keyframes (Flux/SDXL + LoRA)         (free cloud GPU)
   -> Stage 4: motion (LTX-Video / CogVideoX)       (free cloud GPU)
   -> Stage 5: voices (Kokoro) + lip-sync           (laptop + GPU)
   -> Stage 6: assemble episode (ffmpeg/MoviePy)    (laptop)
```

Stage 1 is the foundation: it converts a one-line idea into the structured
**storyboard** every later stage consumes. It runs entirely on the laptop and
is free (LLM free tier). The **character bible** it produces is what keeps
characters on-model in later stages.

## Goal

`toonforge story "a shy robot and a loud cat run a noodle shop" --shots 10`
→ a validated `storyboard.json`.

## The storyboard contract

```jsonc
{
  "title": "Noodle Bot",
  "logline": "A timid robot and a brash cat run a midnight ramen stall.",
  "style": "flat 2D cartoon, thick clean outlines, bold flat colors, Cartoon Network vibe",
  "characters": [
    {
      "id": "rin",
      "name": "Rin",
      "look": "small round robot, teal enamel body, single bent antenna, big oval eyes, stubby arms",
      "voice": "soft, hesitant, higher pitch",
      "palette": "teal, cream, warm grey"
    }
  ],
  "shots": [
    {
      "n": 1,
      "location": "neon noodle stall, rainy night",
      "action": "Rin nervously stirs a giant steaming pot",
      "dialogue": [{"who": "rin", "line": "...table for one?"}],
      "image_prompt": "small teal round robot stirring a giant ramen pot, neon signs, rain, flat 2D cartoon, thick outlines",
      "camera": "slow push-in",
      "seconds": 4
    }
  ]
}
```

## Modules

```
toonforge/
  schema.py        # Storyboard / Character / Shot / Line dataclasses + JSON schema
  prompts.py       # system + user prompt templates
  llm.py           # provider-agnostic: GeminiProvider (REST) + StubProvider
  validate.py      # structural validation, default-filling, reference checks
  story_brain.py   # orchestrates: build prompt -> call provider -> validate
  cli.py           # `toonforge story ...`
```

## LLM providers

- **GeminiProvider** — REST call to `generativelanguage.googleapis.com`, using
  `responseMimeType: application/json` + `responseSchema` so output is valid
  JSON matching the contract. Key from `GEMINI_API_KEY` / `GOOGLE_API_KEY`.
  Model configurable (default a flash model for free-tier friendliness).
- **StubProvider** — deterministic storyboard derived from the premise, no
  network. Lets the whole pipeline be tested/verified with zero cost or keys.

Selection: `gemini` if a key is present, else `stub` (with a printed notice);
overridable via `--provider`.

## Validation rules

- `title`, `logline`, `style` non-empty (defaults filled if missing).
- `characters`: unique `id` (slugified), non-empty `look`.
- `shots`: renumbered 1..N; each has non-empty `action` and `image_prompt`.
- every `dialogue[].who` must reference an existing character `id`
  (unknown refs dropped with a warning, never crash).
- `seconds` clamped to [2, 8]; default 4.

## CLI

```
toonforge story "<premise>"
  --details "<extra context, tone, setting>"
  --shots N            target shot count (default 9)
  --style "<look>"     visual style override
  --provider gemini|stub
  --model NAME         Gemini model id
  --out PATH           default examples/<slug>.json
  --print              echo a human-readable shot list
```

## Verification

- Unit tests: schema round-trip, validation (dangling dialogue ref, renumber,
  clamp), stub end-to-end produces a valid storyboard.
- Stub run verified on the laptop now.
- Real Gemini run verified once the user supplies a free AI Studio key.

## Out of scope (later stages)

Image/video generation, LoRA training, voices, lip-sync, assembly. Stage 1
only emits the plan.
