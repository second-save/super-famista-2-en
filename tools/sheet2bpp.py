"""Draw a 2bpp tile block (a decompressed LZ block or any file) as a 16-wide grid with row labels, zoomed.
    /usr/local/bin/python3 tools/sheet2bpp.py BLOCK.bin OUT.png [FIRST COUNT]"""
import sys

from PIL import Image, ImageDraw

b = open(sys.argv[1], "rb").read()
first = int(sys.argv[3], 0) if len(sys.argv) > 3 else 0
count = int(sys.argv[4], 0) if len(sys.argv) > 4 else len(b) // 16 - first
rows = (count + 15) // 16
Z, CELL = 3, 9
im = Image.new("RGB", (24 + 16 * CELL * Z, rows * CELL * Z), (60, 0, 60))
d = ImageDraw.Draw(im)
shade = [(0, 0, 0), (255, 255, 255), (120, 160, 255), (255, 140, 60)]
for k in range(count):
    t = first + k
    x0, y0 = 24 + (k % 16) * CELL * Z, (k // 16) * CELL * Z
    for y in range(8):
        lo, hi = b[t * 16 + 2 * y], b[t * 16 + 2 * y + 1]
        for x in range(8):
            v = (lo >> (7 - x) & 1) | (hi >> (7 - x) & 1) << 1
            d.rectangle([x0 + x * Z, y0 + y * Z, x0 + x * Z + Z - 1, y0 + y * Z + Z - 1], fill=shade[v])
    if k % 16 == 0:
        d.text((1, y0 + 6), f"{t:03x}"[:3], fill=(255, 255, 0))
im.save(sys.argv[2])
