# toonforge

An automated cartoon pipeline: **prompt → script → characters → animation → voices → episode.**

Built in stages. Your Dell Latitude 5480 runs the orchestration, voices, and
final assembly; the heavy generation (image/video models + character training)
runs on **free cloud GPU** (Kaggle/Colab). Target cost: ≤ ₹500/month.

> **Reality check:** Fully-automatic, broadcast-consistent cartoons are not a
> solved problem in 2026. This produces *impressive short AI cartoons with
> iteration*, not hands-off Adventure Time. See `docs/specs/` for the honest plan.

## Pipeline stages

| # | Stage | Runs where | Status |
|---|-------|-----------|--------|
| 1 | **Story Brain** — prompt → storyboard | Laptop (LLM) | ✅ built |
| 2 | Character consistency (LoRA "auto-train") | Free GPU | planned |
| 3 | Keyframes (Flux/SDXL + LoRA) | Free GPU | planned |
| 4 | Motion (LTX-Video / CogVideoX) | Free GPU | planned |
| 5 | Voices (Kokoro) + lip-sync | Laptop + GPU | planned |
| 6 | Assemble episode (ffmpeg) | Laptop | planned |

## Stage 1: Story Brain (working now)

Turn a one-line idea into a structured storyboard every later stage consumes.

```powershell
cd D:\toonforge
pip install -e .

# Real generation (free Google AI Studio key):
setx GEMINI_API_KEY "your-key-from-aistudio.google.com"
toonforge story "a shy robot and a loud cat run a midnight noodle shop" --shots 10 --print

# No key yet? Test the whole thing offline with a deterministic stub:
toonforge story "a shy robot and a loud cat run a noodle shop" --provider stub --print
```

Output: `examples/<title>.json` — title, logline, locked visual style, a
character bible (with detailed looks for consistency), and a numbered shot list
with image prompts, camera notes, dialogue, and timing.

### Get a free Gemini API key (2 min)

1. Go to **aistudio.google.com** → **Get API key**.
2. Create a key (free tier is plenty for storyboards).
3. `setx GEMINI_API_KEY "..."` and open a new terminal.

This is separate from any "Gemini Pro" chatbot subscription — the **API key** is
what the tool needs.

## CLI

```
toonforge story "<premise>"
  --details "<tone, setting, extra context>"
  --shots N            target shot count (default 9)
  --style "<look>"     visual style override
  --provider auto|gemini|stub   (auto = gemini if key present, else stub)
  --model NAME         Gemini model id (default gemini-2.5-flash)
  --out PATH           output json (default examples/<slug>.json)
  --print              echo a readable shot list
```

## Tests

```powershell
pip install -e .[dev]
pytest
```
