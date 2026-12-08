"""Make a GIF from emu.py --shot-every frames: frame ranges A-B joined, every STEP-th shot.

    /usr/local/bin/python3 tools/make_gif.py DIR OUT.gif MS A-B [A-B ...]   (MS = ms per GIF frame; needs Pillow)
"""
import sys
from pathlib import Path

from PIL import Image

src, out, ms, ranges = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), sys.argv[4:]
frames = []
for r in ranges:
    a, b = map(int, r.split("-"))
    frames += [Image.open(p).convert("RGB") for p in sorted(src.glob("f[0-9]*.png")) if a <= int(p.stem[1:]) <= b]
assert frames, "no frames in range"
pal = frames[len(frames) // 2].quantize(255)  # one palette: SNES scenes use few colours, and it keeps the file small
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
q[0].save(out, save_all=True, append_images=q[1:], duration=ms, loop=0, optimize=True)
print(out, len(q), "frames")
