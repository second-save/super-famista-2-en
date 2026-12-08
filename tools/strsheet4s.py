"""Static view of SF4 `$87:BAC0`/`BAEA` strings: for each cluster of call sites, the LZ sheets (work/sf4/lzall) whose
tiles are non-blank at every byte the cluster's strings use, and a picture of the strings drawn from a chosen sheet.

    python3 tools/strsheet4s.py list                        # clusters: cpu addr, sites, candidate sheets
    /usr/local/bin/python3 tools/strsheet4s.py draw CLUSTER SHEET OUT.png   # CLUSTER = cpu addr of its first site
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = (ROOT / "rom/Super Famista 4 (Japan) (Rev 1).sfc").read_bytes()
LZ = ROOT / "work/sf4/lzall"


def cpu(off):
    return 0x800000 | (off >> 15) << 16 | 0x8000 | off & 0x7FFF


def sites():
    """[(site offset, kind, string offset)] for `LDA #a / LDX #x` (either order) + JSL $87:BAC0 / BAEA."""
    out = []
    for tgt, kind in ((0xBAC0, "b"), (0xBAEA, "b2")):
        for m in re.finditer(re.escape(b"\x22" + tgt.to_bytes(2, "little") + b"\x87"), ROM):
            s = m.start()
            pre = ROM[s - 6:s]
            if pre[0] == 0xA9 and pre[3] == 0xA2:
                a = pre[1] | pre[2] << 8
            elif pre[0] == 0xA2 and pre[3] == 0xA9:
                a = pre[4] | pre[5] << 8
            else:
                continue
            out.append((s, kind, (s >> 15) << 15 | a & 0x7FFF))
    return sorted(out)


def clusters():
    cl = []
    for s in sites():
        if cl and s[0] - cl[-1][-1][0] <= 0x300:
            cl[-1].append(s)
        else:
            cl.append([s])
    return cl


def string(src):
    return list(ROM[src + 1:src + 1 + ROM[src]])


def candidates(cluster):
    used = {b for _, _, src in cluster for b in string(src)}
    used2 = used | {b + 1 for _, k, src in cluster if k == "b2" for b in string(src)}
    out = []
    for f in sorted(LZ.glob("*.bin")):
        d = f.read_bytes()
        n = len(d) // 16
        if max(used2) < n and all(any(d[t * 16:t * 16 + 16]) for t in used2 if t):
            out.append(f.stem)
    return out


def draw(cluster_addr, sheet, png):
    from PIL import Image, ImageDraw
    cl = next(c for c in clusters() if cpu(c[0][0]) == cluster_addr)
    d = (LZ / f"{sheet}.bin").read_bytes()
    z = 3
    rows = []
    seen = set()
    for _, kind, src in cl:
        if src in seen:
            continue
        seen.add(src)
        t = string(src)
        rows.append((src, [t, [x + 1 for x in t]] if kind == "b2" else [t]))
    img = Image.new("RGB", (100 + 32 * 8 * z, sum(len(r) * 8 * z + 4 for _, r in rows) + 4), (255, 255, 255))
    dr = ImageDraw.Draw(img)
    y0 = 2
    for src, lines in rows:
        dr.text((2, y0 + 2), f"{src:06x}", fill=(0, 0, 255))
        for r, tiles in enumerate(lines):
            for i, t in enumerate(tiles[:32]):
                b = d[t * 16:t * 16 + 16]
                for y in range(8):
                    for x in range(8):
                        v = (b[2 * y] >> (7 - x) & 1) | (b[2 * y + 1] >> (7 - x) & 1) << 1
                        if v:
                            X, Y = 100 + (i * 8 + x) * z, y0 + (r * 8 + y) * z
                            dr.rectangle((X, Y, X + z - 1, Y + z - 1), fill=[0, (0, 0, 0), (130, 130, 130), (200, 90, 90)][v])
        y0 += len(lines) * 8 * z + 4
    img.save(png)
    print(png, len(rows))


if __name__ == "__main__":
    if sys.argv[1] == "list":
        for c in clusters():
            print(f"{cpu(c[0][0]):06x} sites={len(c)} strings={len({s for *_, s in c})} cand={candidates(c)[:6]}")
    else:
        draw(int(sys.argv[2], 16), sys.argv[3], sys.argv[4])
