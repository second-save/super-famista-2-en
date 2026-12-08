"""Render one SNES BG layer from a ppudump (VRAM + CGRAM + ppu.txt) as the screen shows it (scroll applied).
    /usr/local/bin/python3 tools/render_bg.py DUMP_PREFIX LAYER(0-3) BPP OUT.png
DUMP_PREFIX = work/x/ppu_000123 (reads .vram.bin .pal.bin .ppu.txt). Colour 0 = magenta (transparent).
"""
import re
import sys

from PIL import Image

pre, layer, bpp, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
v = open(pre + ".vram.bin", "rb").read()
pal = open(pre + ".pal.bin", "rb").read()
txt = open(pre + ".ppu.txt").read()


def reg(name):
    return int(re.search(rf"layers\[{layer}\]\.{name}=(\w+)", txt).group(1).replace("true", "1").replace("false", "0"))


mapw, chrw = reg("tilemapAddress"), reg("chrAddress")
hs, vs, dw, dh = reg("hscroll"), reg("vscroll"), reg("doubleWidth"), reg("doubleHeight")
W, H = 64 if dw else 32, 64 if dh else 32


def entry(mx, my):
    mx %= W
    my %= H
    page = (mx // 32) + (my // 32) * (2 if dw else 1)
    a = (mapw + page * 0x400 + (my % 32) * 32 + mx % 32) * 2
    return v[a] | v[a + 1] << 8


def colour(i):
    c = pal[i * 2] | pal[i * 2 + 1] << 8
    return ((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)


im = Image.new("RGB", (256, 224))
size = 8 * bpp
for sy in range(224):
    for sx in range(256):
        x, y = sx + hs, sy + vs + 1
        e = entry(x // 8, y // 8)
        t, p = e & 0x3FF, e >> 10 & 7
        tx, ty = x % 8, y % 8
        if e & 0x4000:
            tx = 7 - tx
        if e & 0x8000:
            ty = 7 - ty
        base = (chrw * 2 + t * size) & 0xFFFF
        px = 0
        for plane in range(bpp):
            b = v[(base + (plane // 2) * 16 + ty * 2 + (plane & 1)) & 0xFFFF]
            px |= (b >> (7 - tx) & 1) << plane
        if px == 0:
            im.putpixel((sx, sy), (255, 0, 255))
        else:
            im.putpixel((sx, sy), colour((p * (1 << bpp) + px) if bpp < 8 else px) if bpp != 2 or layer > 1
                        else colour(p * 4 + px))
im.save(out)
