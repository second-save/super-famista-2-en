"""Draw the English SF3 title logo ("SUPER" / "FAMISTA" / "3") into games/sf3/logo.bin (needs Pillow; run once).

Same format as tools/make_logo_sf2.py (256x128 colour indices, 32x16 cell palettes, (R) cell). SF3's title palettes
match SF2's layout: palette 2 = SUPER (pale yellows 4-9, browns 10-15, navy 1), palette 1 = FAMISTA (red 7 -> yellow
12) and the 3 (greens 13-15), blues 2-6 extrusion, navy 1. The ball (palette 2 cells kept by the build) sits on SUPER.
    /usr/local/bin/python3 tools/make_logo_sf3.py [preview.png]
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from make_logo_sf1 import mask, place, W, H

OUT = Path(__file__).parents[1] / "games/sf3/logo.bin"
BALL = {(2, 11), (2, 12), (2, 13), (3, 11), (3, 12), (3, 13)}


def main():
    px = [[0] * W for _ in range(H)]
    pal = [[0] * 32 for _ in range(16)]
    place(px, pal, mask("SUPER", 40, 22), 26, 34, grad=[4, 5, 6, 7, 8, 9], outline=1, extrude=3,
          ext_cols=[11, 12, 13], palette=2)
    place(px, pal, mask("FAMISTA", 60, 34), 12, 62, grad=[7, 8, 9, 10, 11, 12], outline=1, extrude=5,
          ext_cols=[6, 5, 4, 3, 2], palette=1, horizontal=True)
    place(px, pal, mask("3", 120, 86), 178, 14, grad=[13, 14, 15], outline=1, extrude=6,
          ext_cols=[6, 5, 4, 3, 2], palette=1)
    for r, c in BALL:
        assert pal[r][c] == 0, f"ball cell {(r, c)} overlaps the text"
    # (R) in navy, right after SUPER
    reg = next((4, c) for c in range(12, 22) if pal[4][c] == 0 and pal[4][c - 1] == 2)
    for y, row in enumerate(["..###..", ".#...#.", "#.##..#", "#.#.#.#", "#.##..#", "#.#.#.#", ".#...#.", "..###.."]):
        for x, p in enumerate(row):
            if p == "#":
                px[reg[0] * 8 + y][reg[1] * 8 + x] = 1
    pal[reg[0]][reg[1]] = 2
    OUT.write_bytes(bytes(v for row in px for v in row) + bytes(p for row in pal for p in row) + bytes(reg))
    print(OUT, "cells", sum(1 for row in pal for p in row if p), "(R) at", reg)
    if len(sys.argv) > 1:
        cols = {1: [(0, 0, 0), (48, 24, 136), (24, 48, 144), (24, 64, 168), (32, 80, 192), (48, 96, 208),
                    (64, 112, 224), (216, 40, 0), (224, 80, 0), (232, 120, 0), (232, 152, 0), (224, 176, 0),
                    (216, 200, 0), (160, 192, 0), (120, 184, 0), (64, 176, 0)],
                2: [(0, 0, 0), (48, 24, 136), (216, 40, 0), (48, 104, 216), (248, 248, 160), (248, 240, 120),
                    (248, 232, 80), (248, 216, 40), (248, 200, 16), (240, 176, 0), (208, 144, 0), (176, 112, 8),
                    (144, 88, 8), (112, 64, 8), (88, 48, 8), (64, 32, 16)]}
        im = Image.new("RGB", (W, H), (136, 184, 248))
        for y in range(H):
            for x in range(W):
                p = pal[y // 8][x // 8]
                if px[y][x] and p:
                    im.putpixel((x, y), cols[p][px[y][x]])
        im.resize((W * 3, H * 3), Image.NEAREST).save(sys.argv[1])


if __name__ == "__main__":
    main()
