"""SF1 in-game BG3 banners (ストライク, バッターアウト...): render each table entry to one PNG (needs Pillow).

Block 0x0EF202 (2bpp, 256 tiles) sits at BG3 tile $100; a banner is 3 rows x 12 map words, 72 bytes per entry.
    /usr/local/bin/python3 tools/banners_sf1.py ROM BLOCK.bin PAL.bin OUT.png [TABLE_OFFSET N]
"""
import struct
import sys

TABLE, COUNT = 0x2524E, 30


def entries(rom, table=TABLE, count=COUNT):
    return [struct.unpack("<36H", rom[table + n * 72:table + n * 72 + 72]) for n in range(count)]


def tile_px(block, t, x, y):
    off = t * 16
    return (block[off + y * 2] >> (7 - x) & 1) | (block[off + y * 2 + 1] >> (7 - x) & 1) << 1


if __name__ == "__main__":
    from PIL import Image
    rom, block, pal = (open(p, "rb").read() for p in sys.argv[1:4])
    table = int(sys.argv[5], 0) if len(sys.argv) > 5 else TABLE
    count = int(sys.argv[6], 0) if len(sys.argv) > 6 else COUNT
    es = entries(rom, table, count)
    img = Image.new("RGB", (96 * 2 + 40, count * 26 * 2), (40, 0, 40))
    for n, e in enumerate(es):
        for i, w in enumerate(e):
            t = (w & 0x3FF) - 0x100
            if not w or not 0 <= t < 256:
                continue
            p = (w >> 10 & 7) * 4
            for y in range(8):
                for x in range(8):
                    xx, yy = (7 - x if w & 0x4000 else x), (7 - y if w & 0x8000 else y)
                    c = tile_px(block, t, xx, yy)
                    col = pal[(p + c) * 2] | pal[(p + c) * 2 + 1] << 8
                    rgb = ((col & 31) << 3, (col >> 5 & 31) << 3, (col >> 10 & 31) << 3) if c else (0, 90, 0)
                    for a in range(2):
                        for b in range(2):
                            img.putpixel((40 + ((i % 12) * 8 + x) * 2 + a, (n * 26 + (i // 12) * 8 + y) * 2 + b), rgb)
    img.save(sys.argv[4])
