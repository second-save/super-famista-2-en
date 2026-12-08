"""Draw a run of 4bpp tiles from a VRAM dump as a grid (16 tiles per row, grey levels, tile numbers every row).

    /usr/local/bin/python3 tools/vramsheet.py VRAM.bin BASE_WORD FIRST COUNT OUT.png [--pal PAL.bin PALNO]
"""
import sys

from PIL import Image, ImageDraw

vram = open(sys.argv[1], "rb").read()
base, first, count, out = int(sys.argv[2], 0), int(sys.argv[3], 0), int(sys.argv[4], 0), sys.argv[5]
pal = None
if "--pal" in sys.argv:
    i = sys.argv.index("--pal")
    cg, n = open(sys.argv[i + 1], "rb").read(), int(sys.argv[i + 2])
    pal = []
    for k in range(16):
        w = cg[(n * 16 + k) * 2] | cg[(n * 16 + k) * 2 + 1] << 8
        pal.append(((w & 31) * 8, (w >> 5 & 31) * 8, (w >> 10 & 31) * 8))
rows = (count + 15) // 16
img = Image.new("RGB", (16 * 9 + 40, rows * 9), (255, 0, 255))
d = ImageDraw.Draw(img)
for k in range(count):
    t = first + k
    o = base * 2 + t * 32
    for y in range(8):
        for x in range(8):
            v = 0
            for p in range(4):
                b = vram[(o + (p // 2) * 16 + y * 2 + (p & 1)) & 0xFFFF]
                v |= (b >> (7 - x) & 1) << p
            c = pal[v] if pal else (v * 17,) * 3
            img.putpixel((40 + (k % 16) * 9 + x, (k // 16) * 9 + y), c)
    if k % 16 == 0:
        d.text((0, (k // 16) * 9 - 2), f"{t:03x}", fill=(0, 0, 0))
img = img.resize((img.width * 3, img.height * 3), Image.NEAREST)
img.save(out)
