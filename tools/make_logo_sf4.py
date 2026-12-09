"""Draw the English SF4 title logo into games/sf4/logo.bin (needs Pillow; run once).

The Japanese logo is スーパー (OBJ 16x16 sprites, palette 1: gold 4-10, browns 11-14, outline 15) over ファミスタ
(BG1 rows 3-11, palette 1: orange -> pink 7-13, blues 2-6, navy outline 1, (R) olive 14); the purple 4 (other
sprites) stays. logo.bin = BG1 canvas 192x72 (screen cols 0-23, rows 3-11) + OBJ canvas 80x32 (screen x 62-141,
y 12-43: the two full rows of SUPER sprites), colour indices. gfx.title_logo writes them into the tiles.
    /usr/local/bin/python3 tools/make_logo_sf4.py [preview.png]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import make_logo_sf1
from make_logo_sf1 import mask, place

OUT = Path(__file__).parents[1] / "games/sf4/logo.bin"
BW, BH = 192, 72     # BG1 canvas
OW, OH = 80, 32      # OBJ canvas
REG = ["..###..", ".#...#.", "#.##..#", "#.#.#.#", "#.##..#", "#.#.#.#", ".#...#.", "..###.."]


def draw(w, h, text, size, box_h, x0, y0, **kw):
    make_logo_sf1.W, make_logo_sf1.H = w, h   # place() clips to W x H
    px = [[0] * w for _ in range(h)]
    pal = [[0] * (w // 8 + 1) for _ in range(h // 8 + 1)]
    ink = mask(text, size, box_h)
    place(px, pal, ink, x0, y0, **kw)
    return px, ink


def main():
    # FAMISTA inside BG1 rows 7-10 x cols 4-17 (canvas x 32-143, y 32-63), every cell there has its own tile
    bg, ink = draw(BW, BH, "FAMISTA", 40, 20, 34, 34, grad=[7, 8, 9, 10, 11, 12, 13], outline=1, extrude=5,
                   ext_cols=[6, 5, 4, 3, 2], palette=1, horizontal=True)
    used = [(x, y) for y in range(BH) for x in range(BW) if bg[y][x]]
    assert min(x for x, _ in used) >= 32 and max(x for x, _ in used) < 144, "FAMISTA too wide"
    assert min(y for _, y in used) >= 32 and max(y for _, y in used) < 64, "FAMISTA too tall"
    rx = max(x for x, _ in used) - 8   # (R) above the A's right edge, row 6 (canvas y 26-33)
    for y, row in enumerate(REG):
        for x, p in enumerate(row):
            if p == "#":
                bg[24 + y][rx + x] = 14
    obj, _ = draw(OW, OH, "SUPER", 32, 18, 4, 4, grad=[4, 5, 6, 7, 8, 9, 10], outline=15, extrude=4,
                  ext_cols=[11, 12, 13, 14], palette=1)
    OUT.write_bytes(bytes(v for row in bg for v in row) + bytes(v for row in obj for v in row))
    print(OUT)
    if len(sys.argv) > 1:
        from PIL import Image
        im = Image.new("RGB", (256, 96), (0, 80, 0))
        bgc = [(0, 0, 0), (48, 24, 136), (48, 40, 152), (48, 56, 168), (48, 72, 184), (48, 88, 200),
               (48, 104, 216), (248, 176, 0), (248, 160, 24), (240, 136, 56), (232, 120, 88), (224, 96, 120),
               (224, 80, 152), (216, 56, 184), (152, 168, 64), (0, 0, 0)]
        obc = [(0, 0, 0)] * 4 + [(248, 248, 120), (248, 240, 64), (248, 224, 16), (248, 208, 8), (248, 184, 8),
                                 (248, 168, 0), (240, 152, 0), (208, 120, 0), (168, 96, 8), (136, 72, 8),
                                 (96, 40, 8), (64, 16, 16)]
        for y in range(BH):
            for x in range(BW):
                if bg[y][x]:
                    im.putpixel((x, 24 + y), bgc[bg[y][x]])
        for y in range(OH):
            for x in range(OW):
                if obj[y][x]:
                    im.putpixel((62 + x, 12 + y), obc[obj[y][x]])
        im.resize((768, 288), Image.NEAREST).save(sys.argv[1])


if __name__ == "__main__":
    main()
