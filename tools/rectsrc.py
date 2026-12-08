"""Where do the tiles of a screen rect come from? For a ppudump, a BG layer (or `obj`) and a cell rect, print the map
entries and, per distinct tile, the LZ blocks in BLOCKDIR holding its bytes (block, offset, offset - tile*size).
    python3 tools/rectsrc.py DUMP_PREFIX LAYER ROW0 ROW1 COL0 COL1 [BLOCKDIR]   (LAYER 0-3, BPP from the BG mode)
A consistent `delta` across the rect's tiles is the block's base: tile t sits at t*size - delta."""
import re
import sys
from collections import Counter
from pathlib import Path

pre, layer = sys.argv[1], int(sys.argv[2])
r0, r1, c0, c1 = (int(a) for a in sys.argv[3:7])
bdir = Path(sys.argv[7] if len(sys.argv) > 7 else "work/sf3/lz_blocks")
v = open(pre + ".vram.bin", "rb").read()
t = open(pre + ".ppu.txt").read()
get = lambda k: re.search(rf"layers\[{layer}\]\.{k}=(\w+)", t).group(1)
mode = int(re.search(r"bgMode=(\d+)", t).group(1))
bpp = {0: [2, 2, 2, 2], 1: [4, 4, 2, 2], 3: [8, 4, 0, 0]}.get(mode, [4, 4, 2, 2])[layer]
size = 8 * bpp
mbase, cbase = int(get("tilemapAddress")) * 2, int(get("chrAddress")) * 2
wide = get("doubleWidth") == "true"
blocks = {f.name: f.read_bytes() for f in sorted(bdir.glob("*.bin"))}
tiles = []
for r in range(r0, r1 + 1):
    row = []
    for c in range(c0, c1 + 1):
        at = mbase + (0x800 if wide and c >= 32 else 0) + (r % 32) * 64 + (c % 32) * 2 + (r // 32) * (0x1000 if wide else 0x800)
        e = int.from_bytes(v[at:at + 2], "little")
        row.append(e)
        tiles.append(e & 0x3FF)
    print(f"{r:2d} " + " ".join(f"{e:04x}" for e in row))
print(f"{bpp}bpp, chr byte {cbase:#x}")
deltas = Counter()
for tile in sorted(set(tiles)):
    data = v[cbase + tile * size:cbase + tile * size + size]
    if not any(data):
        continue
    hits = []
    for name, b in blocks.items():
        i = b.find(data)
        while i >= 0 and len(hits) < 6:
            hits.append((name, i, i - tile * size))
            deltas[name, i - tile * size] += 1
            i = b.find(data, i + 1)
    print(f"tile {tile:03x}: " + ", ".join(f"{n} @{i:#x} (delta {d:#x})" for n, i, d in hits[:4]))
print("most common (block, delta):", deltas.most_common(4))
