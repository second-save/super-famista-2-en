"""Contact sheet of the SF2 scene shots: /usr/local/bin/python3 tools/debug/sheet_sf2.py DIR [SCENE..] -> DIR/_all.png
(default: every scene folder in DIR that has a final.png, in the order of tools/debug/sf2_scene.sh)."""
import os
import re
import sys

from PIL import Image, ImageDraw

root = sys.argv[1]
names = sys.argv[2:]
if not names:
    src = open(os.path.join(os.path.dirname(__file__), "sf2_scene.sh")).read()
    names = re.search(r'SCENES="([^"]*)"', src).group(1).split()
names = [n for n in names if os.path.exists(f"{root}/{n}/final.png")]
cols = 6
out = Image.new("RGB", (256 * cols, 236 * ((len(names) + cols - 1) // cols)), (40, 40, 40))
d = ImageDraw.Draw(out)
for i, n in enumerate(names):
    out.paste(Image.open(f"{root}/{n}/final.png"), ((i % cols) * 256, (i // cols) * 236 + 12))
    d.text(((i % cols) * 256 + 2, (i // cols) * 236), n, fill=(255, 255, 0))
out.save(f"{root}/_all.png")
print(f"{root}/_all.png", len(names))
