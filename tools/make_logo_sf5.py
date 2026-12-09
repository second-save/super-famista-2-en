"""Draw the English SF5 title logo into games/sf5/logo.bin (needs Pillow; run once).

The Japanese logo is スーパー (OBJ palette 0: white 1, yellows 2-12 light -> dark, black 13; 4 32x32 sprites over
8 16x16 at screen x 32-159, y 8-55) over ファミスタ (BG1 rows 2-10, palette 1: blues 1-7 light -> dark, red -> yellow
9-14, black 15; LZ 0x24E45C) and a sprite "5" that stays, like the (R) (BG1 tile $01). logo.bin = BG1 canvas
192x72 (screen cols 0-23, rows 2-10) + OBJ canvas 128x48 (screen x 32-159, y 8-55), colour indices.
gfx.title_logo writes them into the tiles.
    /usr/local/bin/python3 tools/make_logo_sf5.py [preview.png]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from make_logo_sf4 import draw

OUT = Path(__file__).parents[1] / "games/sf5/logo.bin"
BW, BH = 192, 72     # BG1 canvas: screen y 16-87
OW, OH = 128, 48     # OBJ canvas: screen x 32-159, y 8-55


def main():
    # FAMISTA inside rows 6-9 x cols 5-20 (canvas x 40-167, y 32-63): every cell there has its own tile
    bg, _ = draw(BW, BH, "FAMISTA", 40, 22, 42, 33, grad=[9, 10, 11, 12, 13, 14], outline=15, extrude=6,
                 ext_cols=[7, 6, 5, 4, 3, 2], palette=1, horizontal=True)
    used = [(x, y) for y in range(BH) for x in range(BW) if bg[y][x]]
    assert min(x for x, _ in used) >= 40 and max(x for x, _ in used) < 168, "FAMISTA too wide"
    assert min(y for _, y in used) >= 32 and max(y for _, y in used) < 64, "FAMISTA too tall"
    obj, _ = draw(OW, OH, "SUPER", 30, 17, 10, 6, grad=[2, 3, 4, 5, 6, 7, 8], outline=13, extrude=4,
                  ext_cols=[9, 10, 11, 12], palette=0)
    OUT.write_bytes(bytes(v for row in bg for v in row) + bytes(v for row in obj for v in row))
    print(OUT)
    if len(sys.argv) > 1:
        from PIL import Image
        hexes = ("4090f8 3098d8 2898b0 2080a0 186890 104888 083078 001868 880000 c02808 c85010 d87818 e0a020 "
                 "f0c828 f8f038 000000", "401840 f8f8f8 f8f8c0 f8f890 f0e830 e8d028 e0b820 d89818 e0d028 b8b020 "
                 "908810 706008 484000 000000 80a090 507080")
        bgc, obc = ([tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in s.split()] for s in hexes)
        im = Image.new("RGB", (256, 96), (0, 80, 0))
        for y in range(BH):
            for x in range(BW):
                if bg[y][x]:
                    im.putpixel((x, 16 + y), bgc[bg[y][x]])
        for y in range(OH):
            for x in range(OW):
                if obj[y][x]:
                    im.putpixel((32 + x, 8 + y), obc[obj[y][x]])
        im.resize((768, 288), Image.NEAREST).save(sys.argv[1])


if __name__ == "__main__":
    main()
