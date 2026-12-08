"""Find the raw-ROM metatile index list behind a screen: for each 4x4 cell block of a BG map (ppudump), the metatiles
of DEFS (decompressed LZ block or raw ROM offset, 32 bytes per metatile) that reproduce it; then search ROM for an
index row sequence consistent with that.
    python3 tools/metafind.py ROM DUMP_PREFIX LAYER DEFS_FILE_OR_OFFSET [ROW0]
DEFS: a .bin (decompressed block) or a hex file offset of raw defs. ROW0 = first map row the index covers (default 0).
Prints per block row the candidate metatiles, then index candidates (file offset) with the number of matching rows."""
import re
import sys

rom = open(sys.argv[1], "rb").read()
pre, layer, defs_arg = sys.argv[2], int(sys.argv[3]), sys.argv[4]
row0 = int(sys.argv[5]) if len(sys.argv) > 5 else 0
v = open(pre + ".vram.bin", "rb").read()
t = open(pre + ".ppu.txt").read()
mbase = int(re.search(rf"layers\[{layer}\]\.tilemapAddress=(\d+)", t).group(1)) * 2
defs = open(defs_arg, "rb").read() if defs_arg.endswith(".bin") else rom[int(defs_arg, 16):int(defs_arg, 16) + 0x4000]
n = len(defs) // 32


def cell(r, c):
    at = mbase + (r % 32) * 64 + (c % 32) * 2 + (r // 32) * 0x800
    return v[at] | v[at + 1] << 8


rows = []
for br in range(8):
    line = []
    for bc in range(8):
        want = [cell(row0 + br * 4 + y, bc * 4 + x) for y in range(4) for x in range(4)]
        cands = [m for m in range(n) if [defs[m * 32 + 2 * i] | defs[m * 32 + 2 * i + 1] << 8 for i in range(16)] == want]
        line.append(cands)
    rows.append(line)
    print(br, [c[:3] for c in line])
# search: index rows are 8 words; score each ROM offset by how many of the 8 block rows it matches
best = []
first = [c for c in rows[0]]
if all(first):
    pat = first
    for o in range(0, len(rom) - 128, 2):
        score = 0
        for br in range(8):
            ok = all((rom[o + 2 * (br * 8 + k)] | rom[o + 2 * (br * 8 + k) + 1] << 8) in rows[br][k] for k in range(8)
                     if rows[br][k])
            score += ok and any(rows[br])
        if score >= 6:
            best.append((score, o))
for s, o in sorted(best, reverse=True)[:8]:
    print(f"index at file {o:#08x} (${(o >> 15) | 0x80:02X}:{o & 0x7FFF | 0x8000:04X}): {s}/8 rows")
