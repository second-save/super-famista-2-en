"""Render an 8bpp (Mode 7 linear, 64 bytes per tile) LZ block as a tile sheet, 16 tiles per row, with a palette
from a ppudump.  /usr/local/bin/python3 tools/render_m7chr.py ROM BLOCK_HEX PAL_PREFIX OUT.png [--zoom N]
"""
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from famlz import decompress

rom = open(sys.argv[1], "rb").read()
data = decompress(rom, int(sys.argv[2], 16))[0]
pal = open(sys.argv[3] + ".pal.bin", "rb").read()
zoom = int(sys.argv[sys.argv.index("--zoom") + 1]) if "--zoom" in sys.argv else 2
cols = [((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)
        for c in (pal[i * 2] | pal[i * 2 + 1] << 8 for i in range(256))]
n = len(data) // 64
im = Image.new("RGB", (16 * 9, (n + 15) // 16 * 9), (255, 0, 255))
for t in range(n):
    for y in range(8):
        for x in range(8):
            im.putpixel((t % 16 * 9 + x, t // 16 * 9 + y), cols[data[t * 64 + y * 8 + x]])
im.resize((im.width * zoom, im.height * zoom), Image.NEAREST).save(sys.argv[4])
print(len(data), "bytes,", n, "tiles")
