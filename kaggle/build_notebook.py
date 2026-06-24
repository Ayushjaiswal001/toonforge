"""Build a valid Kaggle .ipynb for toonforge Stage 1 + keyframes + Hindi narration.

Run:  python build_notebook.py
Emits: toonforge_kaggle.ipynb
"""

import json
from pathlib import Path

CELLS = []


def md(text):
    CELLS.append(("markdown", text))


def code(text):
    CELLS.append(("code", text))


md("""# toonforge - Kaggle: Story + Characters + Keyframes + Hindi Narration

**Prompt -> Hindi storyboard (Gemini) -> drawn characters & keyframes (SDXL) -> Hindi voice (edge-tts) -> narrated animatic.**

### Before you Run All
1. **Settings -> Accelerator -> GPU T4 x2** (the drawing needs a GPU).
2. **Settings -> Internet -> On**.
3. **Add-ons -> Secrets -> `GEMINI_API_KEY`** (attach it to this notebook).
4. In the **Story Brain** cell set **`PREMISE`** (Hindi or English - the story is written in `LANGUAGE`).
5. **Run All**. Download **`toonforge_output.zip`** from the Output panel.

**Language design:** story, dialogue and narration are written in **`LANGUAGE`** (default Hindi),
but `image_prompt`, visual `style` and character `look` stay **English** so the image model draws well.
This is the *look + voice* stage; real motion (image-to-video) is the next notebook.
""")

code("""# 1) Gemini key from Kaggle Secrets
import os, sys
try:
    from kaggle_secrets import UserSecretsClient
    GEMINI_API_KEY = UserSecretsClient().get_secret("GEMINI_API_KEY")
except Exception:
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
assert GEMINI_API_KEY, "Add GEMINI_API_KEY under Add-ons -> Secrets and attach it to this notebook"
print("Gemini key loaded:", GEMINI_API_KEY[:6] + "...")
""")

code('''# 2) STORY BRAIN  ->  storyboard.json   (edit PREMISE and LANGUAGE)
import json, requests

PREMISE  = "a shy robot and a loud cat run a midnight noodle shop"   # <-- EDIT ME (Hindi or English)
LANGUAGE = "Hindi"          # story + dialogue + narration language (Devanagari for Hindi)
DETAILS  = "warm, funny, cozy; a tiny self-contained story with a beginning, a turn, and a button"
N_SHOTS  = 8
STYLE    = "flat 2D cartoon, thick clean outlines, bold flat colors, simple shapes, expressive faces, Cartoon Network vibe"
GEMINI_MODEL = "gemini-2.5-flash"   # try gemini-2.5-pro for richer stories

SYSTEM = (
 "You are a cartoon showrunner and storyboard artist for an automated animation pipeline. "
 f"Write the STORY in {LANGUAGE}. Specifically, these fields MUST be in {LANGUAGE}: 'logline', "
 "each shot's 'action', each shot's 'narration' (a short vivid storyteller line), and every "
 "'dialogue' line. These fields MUST stay in ENGLISH because an image model reads them: 'style', "
 "every shot's 'image_prompt', and each character's 'look'. A character 'name' may be in "
 f"{LANGUAGE}. Design 1-3 characters with EXTREMELY specific, consistent English 'look' "
 "descriptions (body shape, exact colors, distinctive features) so the character can be redrawn "
 "identically. Every image_prompt must NAME the character visual anchors and end by restating the "
 "style. One clear action per shot, a camera note, 2-6 seconds. 'dialogue' 'who' must be a "
 "character id you defined. Output ONLY JSON matching the schema."
)

RESPONSE_SCHEMA = {
  "type":"object",
  "properties":{
    "title":{"type":"string"},"logline":{"type":"string"},"style":{"type":"string"},
    "characters":{"type":"array","items":{"type":"object","properties":{
        "id":{"type":"string"},"name":{"type":"string"},"look":{"type":"string"},
        "voice":{"type":"string"},"palette":{"type":"string"}},
        "required":["id","name","look"]}},
    "shots":{"type":"array","items":{"type":"object","properties":{
        "n":{"type":"integer"},"location":{"type":"string"},"action":{"type":"string"},
        "narration":{"type":"string"},
        "image_prompt":{"type":"string"},"camera":{"type":"string"},"seconds":{"type":"number"},
        "dialogue":{"type":"array","items":{"type":"object","properties":{
            "who":{"type":"string"},"line":{"type":"string"}},"required":["who","line"]}}},
        "required":["n","location","action","narration","image_prompt"]}}
  },
  "required":["title","logline","style","characters","shots"]
}

user = (f"Premise: {PREMISE}\\n\\nExtra details: {DETAILS}\\n\\nVisual style (English): {STYLE}\\n\\n"
        f"Write the story in {LANGUAGE}. Make exactly {N_SHOTS} shots, roughly 60 seconds total. "
        f"Return the storyboard as JSON now.")

url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
body = {
  "system_instruction":{"parts":[{"text":SYSTEM}]},
  "contents":[{"role":"user","parts":[{"text":user}]}],
  "generationConfig":{"responseMimeType":"application/json","responseSchema":RESPONSE_SCHEMA,
                      "temperature":0.95,"maxOutputTokens":8192},
}
r = requests.post(url, params={"key":GEMINI_API_KEY}, json=body, timeout=120)
r.raise_for_status()
sb = json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])

for i, s in enumerate(sb["shots"], 1):
    s["n"] = i
    s["seconds"] = max(2, min(8, float(s.get("seconds", 4))))
ids = {c["id"].lower(): c for c in sb["characters"]}
for c in sb["characters"]: c["id"] = c["id"].lower()
for s in sb["shots"]:
    s["dialogue"] = [d for d in s.get("dialogue", []) if d.get("who","").lower() in ids]

json.dump(sb, open("/kaggle/working/storyboard.json","w"), indent=2, ensure_ascii=False)

print(sb["title"], "-", len(sb["shots"]), "shots,", len(sb["characters"]), "characters")
print("Logline:", sb["logline"], "\\n")
for c in sb["characters"]:
    print(f'  @{c["id"]} {c["name"]}: {c["look"]}')
print()
for s in sb["shots"]:
    print(f'  [{s["n"]}] ({s["seconds"]:.0f}s) {s["action"]}')
    print(f'        narration: {s.get("narration","")}')
    for d in s.get("dialogue", []):
        print(f'        {d["who"]}: {d["line"]}')
''')

code("""# 3) Install image + voice stack
import subprocess, sys
subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-U",
                "diffusers", "transformers", "accelerate", "safetensors", "edge-tts"], check=True)
print("installed.")
""")

code('''# 4) Load SDXL on the GPU
import torch
from diffusers import StableDiffusionXLPipeline
assert torch.cuda.is_available(), "No GPU! Settings -> Accelerator -> GPU T4 x2"
print("GPU:", torch.cuda.get_device_name(0))
pipe = StableDiffusionXLPipeline.from_pretrained(
    "stabilityai/stable-diffusion-xl-base-1.0",
    torch_dtype=torch.float16, variant="fp16", use_safetensors=True,
).to("cuda")
pipe.set_progress_bar_config(disable=True)
pipe.enable_vae_slicing(); pipe.enable_attention_slicing()
NEG = "blurry, lowres, extra limbs, deformed, bad anatomy, text, watermark, signature, photo, 3d render, realistic"
def render(prompt, seed, w=1024, h=576, steps=30, cfg=7.0):
    g = torch.Generator("cuda").manual_seed(int(seed))
    return pipe(prompt=prompt, negative_prompt=NEG, width=w, height=h,
                num_inference_steps=steps, guidance_scale=cfg, generator=g).images[0]
print("SDXL ready.")
''')

code('''# 5) Character reference sheets (English look -> consistent design)
import os, json
sb = json.load(open("/kaggle/working/storyboard.json"))
os.makedirs("/kaggle/working/chars", exist_ok=True)
for i, c in enumerate(sb["characters"]):
    prompt = f'character reference sheet, full body, {c["look"]}, {sb["style"]}, plain white background, model sheet'
    render(prompt, seed=1000 + i).save(f'/kaggle/working/chars/{c["id"]}.png')
    print("drew character:", c["id"])
''')

code('''# 6) Keyframe per shot (English image_prompt)
import os, json
sb = json.load(open("/kaggle/working/storyboard.json"))
os.makedirs("/kaggle/working/shots", exist_ok=True)
for s in sb["shots"]:
    prompt = f'{s["image_prompt"]}, {sb["style"]}'
    render(prompt, seed=4000 + s["n"]).save(f'/kaggle/working/shots/shot_{s["n"]:02d}.png')
    print("drew shot", s["n"])
''')

code('''# 7) Hindi narration with edge-tts (free neural voices)
import subprocess, json, os
sb = json.load(open("/kaggle/working/storyboard.json"))
NARRATION_VOICE = "hi-IN-SwaraNeural"   # female; or "hi-IN-MadhurNeural" (male)
os.makedirs("/kaggle/working/narration", exist_ok=True)

def audio_dur(p):
    out = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
                          "-of","default=nw=1:nk=1",p], capture_output=True, text=True)
    try: return float(out.stdout.strip())
    except Exception: return 0.0

narr = []
for s in sb["shots"]:
    text = (s.get("narration") or " ".join(d["line"] for d in s.get("dialogue", []))).strip()
    mp3 = f'/kaggle/working/narration/shot_{s["n"]:02d}.mp3'
    ok = False
    if text:
        r = subprocess.run(["edge-tts","--voice",NARRATION_VOICE,"--text",text,"--write-media",mp3],
                           capture_output=True, text=True)
        ok = (r.returncode == 0 and os.path.exists(mp3))
        if not ok: print("tts shot", s["n"], "failed:", r.stderr[-200:])
    narr.append({"n":s["n"], "mp3":mp3 if ok else None,
                 "dur":audio_dur(mp3) if ok else 0.0, "seconds":float(s.get("seconds",4))})
json.dump(narr, open("/kaggle/working/narration.json","w"))
print("narrated", sum(1 for x in narr if x["mp3"]), "of", len(narr), "shots")
''')

code('''# 8) Narrated animatic: each keyframe timed to its Hindi voice line
import json, subprocess, os
sb = json.load(open("/kaggle/working/storyboard.json"))
narr = {x["n"]: x for x in json.load(open("/kaggle/working/narration.json"))}
os.makedirs("/kaggle/working/_clips", exist_ok=True)
VF = ("scale=1024:576:force_original_aspect_ratio=decrease,"
      "pad=1024:576:(ow-iw)/2:(oh-ih)/2,format=yuv420p")
clips = []
for s in sb["shots"]:
    n = s["n"]; img = f'/kaggle/working/shots/shot_{n:02d}.png'
    info = narr.get(n, {}); d = max(float(s.get("seconds",4)), info.get("dur",0) + 0.6)
    clip = f'/kaggle/working/_clips/clip_{n:02d}.mp4'
    if info.get("mp3"):
        cmd = ["ffmpeg","-y","-loop","1","-i",img,"-i",info["mp3"],"-t",f"{d:.2f}","-vf",VF,
               "-c:v","libx264","-pix_fmt","yuv420p","-r","30","-c:a","aac","-b:a","160k","-af","apad","-shortest",clip]
    else:
        cmd = ["ffmpeg","-y","-loop","1","-i",img,"-f","lavfi","-i","anullsrc=r=44100:cl=stereo",
               "-t",f"{d:.2f}","-vf",VF,"-c:v","libx264","-pix_fmt","yuv420p","-r","30","-c:a","aac","-shortest",clip]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode == 0: clips.append(clip)
    else: print("clip", n, "error:", r.stderr[-300:])
lst = "/kaggle/working/_clips/list.txt"
open(lst,"w").write("".join(f"file '{c}'\\n" for c in clips))
out = "/kaggle/working/cartoon_hindi.mp4"
r = subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-c","copy",out], capture_output=True, text=True)
if r.returncode != 0:
    subprocess.run(["ffmpeg","-y","-f","concat","-safe","0","-i",lst,"-c:v","libx264","-c:a","aac",out], check=False)
print("wrote", out)
''')

code("""# 9) Zip outputs to download
import shutil
shutil.make_archive("/kaggle/working/toonforge_output", "zip", "/kaggle/working")
print("Done. Download 'toonforge_output.zip' ->")
print("  storyboard.json, chars/*.png, shots/*.png, narration/*.mp3, cartoon_hindi.mp4")
""")

md("""## Next notebook: real motion + character lock

Once the look and the Hindi voice feel right, the next step animates each keyframe with an
image-to-video model (**LTX-Video / CogVideoX**), gives each character a distinct voice, adds
lip-sync, and (if characters drift) trains a **character LoRA** on the reference sheets to lock them.
On-screen Hindi captions, if you want them, need a Devanagari font (Noto Sans Devanagari) - we'll
add that when we burn in subtitles.
""")


def main():
    cells = []
    for ctype, src in CELLS:
        cell = {"cell_type": ctype, "metadata": {}, "source": src.splitlines(keepends=True)}
        if ctype == "code":
            cell["execution_count"] = None
            cell["outputs"] = []
        cells.append(cell)
    nb = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"name": "python3", "display_name": "Python 3", "language": "python"},
            "language_info": {"name": "python"},
            "accelerator": "GPU",
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    out = Path(__file__).resolve().parent / "toonforge_kaggle.ipynb"
    out.write_text(json.dumps(nb, indent=1), encoding="utf-8")
    print(f"wrote {out}  ({len(cells)} cells)")


if __name__ == "__main__":
    main()
