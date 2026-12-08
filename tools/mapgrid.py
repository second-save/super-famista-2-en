"""Print a BG tilemap from a VRAM dump as a grid of tile numbers (and palette) to pick text rectangles.

    python3 tools/mapgrid.py VRAM.bin MAPWORD [ROWS] [--pal]
"""
import sys
from pathlib import Path

vram = Path(sys.argv[1]).read_bytes()
mw = int(sys.argv[2], 0)
rows = int(sys.argv[3]) if len(sys.argv) > 3 and sys.argv[3].isdigit() else 32
pal = "--pal" in sys.argv
print("    " + " ".join(f"{c:>3}" if not pal else f"{c:>5}" for c in range(32)))
for y in range(rows):
    out = []
    for x in range(32):
        a = (mw + y * 32 + x) * 2
        e = vram[a] | vram[a + 1] << 8
        out.append(f"{e & 0x3FF:03x}" + (f":{e >> 10 & 7}" if pal else ""))
    print(f"{y:>2}  " + " ".join(out))
