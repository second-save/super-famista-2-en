"""Visual-QA tour sheets for SF2: EN | JP side by side at 2x, one PNG per scene.
    tools/debug/sf2_scene.sh all work/qa/sf2/runs
    tools/debug/sf2_scene.sh all work/qa/sf2/runs_jp "rom/Super Famista 2 (Japan).sfc"
    (+ newsscroll: emu.py --state-in runs*/news/scene.mss, route "10 -;90 right;10 -;90 down;10 -;90 left;10 -",
       --shots 105,205,305 -> runs*/newsscroll)
    /usr/local/bin/python3 tools/debug/tour_sf2.py   -> work/qa/sf2/tour/<scene>_sheet.png
"""
import glob
import os

from PIL import Image, ImageDraw

Q = "work/qa/sf2"
shots = sorted(glob.glob(f"{Q}/runs/*/final.png")) + sorted(glob.glob(f"{Q}/runs/newsscroll/f*.png"))
os.makedirs(f"{Q}/tour", exist_ok=True)
for en in shots:
    rel = os.path.relpath(en, f"{Q}/runs")
    scene = os.path.dirname(rel) if rel.endswith("final.png") else "news_" + os.path.basename(rel)[:-4]
    jp = f"{Q}/runs_jp/{rel}"
    out = Image.new("RGB", (1040, 470), (40, 40, 40))
    d = ImageDraw.Draw(out)
    for i, (p, tag) in enumerate(((en, "EN build"), (jp, "JP original"))):
        if os.path.exists(p):
            out.paste(Image.open(p).convert("RGB").resize((512, 448), Image.NEAREST), (i * 528, 20))
        d.text((i * 528 + 4, 4), f"{scene}: {tag}", fill=(255, 255, 0))
    out.save(f"{Q}/tour/{scene}_sheet.png")
print(len(shots), "sheets")
