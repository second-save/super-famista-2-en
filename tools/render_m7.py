"""Render the whole Mode 7 plane (128x128 tiles, 1024x1024 px) from a ppudump; optional crop and zoom.
    /usr/local/bin/python3 tools/render_m7.py DUMP_PREFIX OUT.png [x,y,w,h] [--zoom N] [--grid]
--grid prints each map cell's tile number (hex) for the crop instead of drawing.
"""
import sys

from PIL import Image

pre, out = sys.argv[1], sys.argv[2]
args = sys.argv[3:]
crop = next((tuple(map(int, a.split(","))) for a in args if "," in a), (0, 0, 1024, 1024))
zoom = int(args[args.index("--zoom") + 1]) if "--zoom" in args else 1
v = open(pre + ".vram.bin", "rb").read()
pal = open(pre + ".pal.bin", "rb").read()
mp, ch = v[0::2][:0x4000], v[1::2][:0x4000]
if "--grid" in args:
    x, y, w, h = crop
    for r in range(y // 8, (y + h + 7) // 8):
        print(f"{r:3}", " ".join(f"{mp[r * 128 + c]:02x}" for c in range(x // 8, (x + w + 7) // 8)))
    sys.exit()
cols = [((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)
        for c in (pal[i * 2] | pal[i * 2 + 1] << 8 for i in range(256))]
x0, y0, w, h = crop
im = Image.new("RGB", (w, h))
for y in range(h):
    for x in range(w):
        X, Y = x0 + x, y0 + y
        t = mp[(Y // 8) * 128 + X // 8]
        im.putpixel((x, y), cols[ch[t * 64 + (Y % 8) * 8 + X % 8]])
if zoom > 1:
    im = im.resize((w * zoom, h * zoom), Image.NEAREST)
im.save(out)
