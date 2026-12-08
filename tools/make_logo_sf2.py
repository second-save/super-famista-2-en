"""Draw the English SF2 title logo ("SUPER" / "FAMISTA" / "2") into games/sf2/logo.bin (needs Pillow; run once).

Same format and drawing helpers as tools/make_logo_sf1.py: 256x128 colour indices, then 32x16 cell palettes, then
the (R) cell. Palette 2 = SUPER (yellow 4-11, browns 12-15, navy 1), palette 1 = FAMISTA and the 2 (yellow -> red
7-15 left to right, blues 2-6 extrusion, navy 1). The ball (palette 2 cells kept by the build) sits on SUPER.
    /usr/local/bin/python3 tools/make_logo_sf2.py [preview.png]
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from make_logo_sf1 import mask, place, W, H

OUT = Path(__file__).parents[1] / "games/sf2/logo.bin"
BALL = {(2, 12), (2, 13), (2, 14), (3, 12), (3, 13), (3, 14)}


def main():
    px = [[0] * W for _ in range(H)]
    pal = [[0] * 32 for _ in range(16)]
    place(px, pal, mask("SUPER", 40, 22), 34, 34, grad=[4, 5, 6, 7, 8, 9, 10, 11], outline=1, extrude=3,
          ext_cols=[12, 13, 14], palette=2)
    place(px, pal, mask("FAMISTA", 60, 34), 18, 62, grad=[7, 8, 9, 10, 11, 12], outline=1, extrude=5,
          ext_cols=[6, 5, 4, 3, 2], palette=1, horizontal=True)
    place(px, pal, mask("2", 120, 82), 182, 14, grad=[11, 12, 13, 14, 15], outline=1, extrude=6,
          ext_cols=[6, 5, 4, 3, 2], palette=1)
    for r, c in BALL:
        assert pal[r][c] == 0, f"ball cell {(r, c)} overlaps the text"
    # (R), drawn here (the original straddles two cells shared with its 2): yellow, right after SUPER
    reg = next((4, c) for c in range(13, 22) if pal[4][c] == 0 and pal[4][c - 1] == 2)
    for y, row in enumerate(["..###..", ".#...#.", "#.##..#", "#.#.#.#", "#.##..#", "#.#.#.#", ".#...#.", "..###.."]):
        for x, p in enumerate(row):
            if p == "#":
                px[reg[0] * 8 + y][reg[1] * 8 + x] = 2
    pal[reg[0]][reg[1]] = 2
    OUT.write_bytes(bytes(v for row in px for v in row) + bytes(p for row in pal for p in row) + bytes(reg))
    print(OUT, "cells", sum(1 for row in pal for p in row if p), "(R) at", reg)
    if len(sys.argv) > 1:
        cols = {1: [(0, 0, 0), (48, 24, 136), (8, 56, 144), (16, 64, 160), (24, 80, 184), (32, 88, 200),
                    (48, 104, 216), (248, 248, 0), (248, 224, 0), (240, 192, 0), (240, 160, 0), (232, 128, 0),
                    (224, 96, 0), (216, 56, 0), (216, 32, 0), (208, 0, 0)],
                2: [(0, 0, 0), (48, 24, 136), (248, 248, 0), (48, 104, 216), (248, 248, 120), (248, 240, 64),
                    (248, 224, 16), (248, 208, 8), (248, 184, 8), (248, 168, 0), (240, 152, 0), (208, 120, 0),
                    (168, 96, 8), (136, 72, 8), (96, 40, 8), (64, 16, 16)]}
        im = Image.new("RGB", (W, H), (136, 184, 248))
        for y in range(H):
            for x in range(W):
                p = pal[y // 8][x // 8]
                if px[y][x] and p:
                    im.putpixel((x, y), cols[p][px[y][x]])
        im.resize((W * 3, H * 3), Image.NEAREST).save(sys.argv[1])


if __name__ == "__main__":
    main()
