"""Print a BG layer's tilemap rows from a ppudump (Mesen ppu.txt map addresses are in words):
    python3 tools/maprows.py DUMP_PREFIX LAYER [ROW0 ROW1] [--all]   (rows with >2 distinct entries unless --all)
Entries are printed as 4-hex-digit words (vhopppcc cccccccc); a 64-wide map prints both screens."""
import re
import sys

pre, layer = sys.argv[1], int(sys.argv[2])
nums = [int(a) for a in sys.argv[3:] if a.isdigit()]
r0, r1 = (nums + [0, 63])[:2] if nums else (0, 63)
v = open(pre + ".vram.bin", "rb").read()
t = open(pre + ".ppu.txt").read()
get = lambda k: re.search(rf"layers\[{layer}\]\.{k}=(\w+)", t).group(1)
base = int(get("tilemapAddress")) * 2
wide, tall = get("doubleWidth") == "true", get("doubleHeight") == "true"
for row in range(r0, min(r1, 63 if tall else 31) + 1):
    words = []
    for scr in (0, 1) if wide else (0,):
        at = base + scr * 0x800 + (row // 32) * (0x1000 if wide else 0x800) + (row % 32) * 64
        words += [int.from_bytes(v[at + 2 * c:at + 2 * c + 2], "little") for c in range(32)]
    if "--all" in sys.argv or len(set(words)) > 2:
        print(f"{row:2d} " + " ".join(f"{w:04x}" for w in words))
