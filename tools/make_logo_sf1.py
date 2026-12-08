"""Draw the English SF1 title logo ("SUPER" / "FAMISTA") into games/sf1/logo.bin (needs Pillow; run once).

Output: 256x128 colour indices (one byte each, 0 = transparent), then 32x16 cell palettes (0 = empty cell).
The build (games/sf1/gfx.py logo_*) tiles it into the logo block and its metatiles; the original ball and the
(R) mark are kept by the build, the (R) placed at the cell this script picks (byte 0 / 1 after the palettes).
Font: Avenir Next Condensed Heavy Italic (macOS system font), rendered once; only the pixels ship.
    /usr/local/bin/python3 tools/make_logo_sf1.py [preview.png]
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = ("/System/Library/Fonts/Avenir Next Condensed.ttc", 9)
W, H = 256, 128
OUT = Path(__file__).parents[1] / "games/sf1/logo.bin"
BALL = {(4, 15), (4, 16), (4, 17), (5, 15), (5, 16), (5, 17)}  # cells kept from the original (palette 3)


def mask(text, size, box_h):
    f = ImageFont.truetype(FONT[0], size, index=FONT[1])
    l, t, r, b = f.getbbox(text)
    im = Image.new("L", (r - l + 4, b - t + 4), 0)
    ImageDraw.Draw(im).text((2 - l, 2 - t), text, font=f, fill=255)
    im = im.point(lambda v: 255 if v >= 128 else 0)
    bb = im.getbbox()
    im = im.crop(bb)
    if im.height != box_h:
        im = im.resize((round(im.width * box_h / im.height), box_h), Image.NEAREST)
    return {(x, y) for y in range(im.height) for x in range(im.width) if im.getpixel((x, y))}


def place(px, pal, ink, x0, y0, grad, outline, extrude, ext_cols, palette, horizontal=False):
    ink = {(x + x0, y + y0) for x, y in ink}
    xs = [x for x, _ in ink]
    ys = [y for _, y in ink]
    x_lo, x_hi, y_lo, y_hi = min(xs), max(xs), min(ys), max(ys)
    layer = {}
    for d in range(extrude, 0, -1):  # extrusion down-right, darker further back
        for x, y in ink:
            layer[x + d // 2, y + d] = ext_cols[min(len(ext_cols) - 1, (d - 1) * len(ext_cols) // extrude)]
    body = set(ink)
    for x, y in body:
        t = (x - x_lo) / max(1, x_hi - x_lo) if horizontal else (y - y_lo) / max(1, y_hi - y_lo)
        layer[x, y] = grad[min(len(grad) - 1, int(t * len(grad)))]
    edge = {(x + a, y + b) for x, y in layer for a in (-1, 0, 1) for b in (-1, 0, 1)} - set(layer)
    for p in edge:
        layer[p] = outline
    for (x, y), v in layer.items():
        if 0 <= x < W and 0 <= y < H:
            px[y][x] = v
            pal[y // 8][x // 8] = palette


def main():
    px = [[0] * W for _ in range(H)]
    pal = [[0] * 32 for _ in range(16)]
    # SUPER: palette 1 (1-7 yellow -> orange, 9-11 browns, 12 near-black), left of the ball, rows 3-6
    place(px, pal, mask("SUPER", 40, 22), 28, 28, grad=[1, 2, 3, 4, 5, 6, 7], outline=12, extrude=3,
          ext_cols=[9, 10, 11], palette=1)
    # FAMISTA: palette 2 (9-15 red -> yellow, 2-7 teal, 1 darkest, 8 blue), rows 7-12
    place(px, pal, mask("FAMISTA", 60, 34), 40, 60, grad=[9, 10, 11, 12, 13, 14, 15], outline=1, extrude=6,
          ext_cols=[7, 6, 5, 4, 3], palette=2, horizontal=True)
    for r, c in BALL:
        assert pal[r][c] == 0, f"ball cell {(r, c)} overlaps the text"
    used = [c for c in range(32) if pal[8][c] == 2]
    reg = (8, max(used) + 1)  # (R) just right of FAMISTA's cap row
    assert pal[reg[0]][reg[1]] == 0
    OUT.write_bytes(bytes(v for row in px for v in row) + bytes(p for row in pal for p in row) + bytes(reg))
    cells = sum(1 for row in pal for p in row if p)
    print(OUT, "cells", cells, "+ 7 kept, (R) at", reg)
    if len(sys.argv) > 1:
        cols = {1: [(0, 0, 0), (248, 248, 120), (248, 240, 64), (248, 224, 16), (248, 208, 8), (248, 184, 8),
                    (248, 168, 0), (240, 152, 0), (208, 120, 0), (168, 88, 0), (136, 56, 0), (96, 24, 0),
                    (64, 0, 0)],
                2: [(0, 0, 0), (24, 40, 40), (24, 48, 48), (32, 64, 64), (32, 88, 88), (32, 104, 104),
                    (80, 128, 128), (128, 152, 152), (40, 120, 168), (248, 16, 40), (248, 48, 32), (248, 80, 24),
                    (240, 112, 16), (240, 152, 8), (240, 184, 0), (232, 216, 0)]}
        im = Image.new("RGB", (W, H), (136, 184, 248))
        for y in range(H):
            for x in range(W):
                p = pal[y // 8][x // 8]
                if px[y][x] and p:
                    im.putpixel((x, y), cols[p][px[y][x]])
        im.resize((W * 3, H * 3), Image.NEAREST).save(sys.argv[1])


if __name__ == "__main__":
    main()
