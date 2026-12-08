"""Substitution panel headers (SF1, SF2: 守備交代 / 代打 / リリーフ / 代走): BG1 4bpp block, 4x4 metatiles raw in ROM at
meta (16 words each, 3 per 12x4 header). Rebuilt on one frame layout with 20 fresh tiles each for the text rows 1-2,
cols 1-10 (checker 0x3D under one or two lines of name-font capitals; SF1 colours fill 12, shadow 11).
heads = [(first metatile, [lines])]; nmeta = metatiles in the table (for the pool: tiles only the headers use).
"""
import struct

import gfxtext

FRAME = [[0x0A] + [0x0B] * 10 + [0x13], [0x14] + [None] * 10 + [0x1F], [0x14] + [None] * 10 + [0x1F],
         [0x2A] + [0x2B] * 10 + [0x35]]
KEEP = {0x0A, 0x0B, 0x13, 0x14, 0x1F, 0x2A, 0x2B, 0x35, 0x3D}


def pool(rom, meta, heads, nmeta):
    """Tiles only the headers use (frame tiles kept), in order."""
    head = {k + i for k, _ in heads for i in range(3)}
    used = {False: set(), True: set()}
    for k in range(nmeta):
        for w in struct.unpack("<16H", rom[meta + k * 32:meta + k * 32 + 32]):
            used[k in head].add(w & 0x3FF)
    p = sorted(used[True] - used[False] - KEEP)
    assert len(p) >= 20 * len(heads), len(p)
    return p


def tile_edit(rom, meta, heads, nmeta, fill=12, shadow=11):
    def fn(b):
        import namefont
        tiles = pool(rom, meta, heads, nmeta)
        checker = bytes(b[0x3D * 32:0x3D * 32 + 32])
        for h, (_, lines) in enumerate(heads):
            img = {}
            tops = [5] if len(lines) == 1 else [1, 9]
            for line, top in zip(lines, tops):
                w = sum(len(namefont.GLYPHS[c][0]) for c in line) + len(line) - 1
                x = (80 - w) // 2
                for c in line:
                    g = namefont.GLYPHS[c]
                    for y, row in enumerate(g[:6]):
                        for dx, p in enumerate(row):
                            if p == "#":
                                img.setdefault((x + dx + 1, top + y + 1), shadow)
                                img[x + dx, top + y] = fill
                    x += len(g[0]) + 1
            for i in range(20):
                t = tiles[h * 20 + i]
                b[t * 32:t * 32 + 32] = checker
                r, c = divmod(i, 10)
                for y in range(8):
                    for x in range(8):
                        v = img.get((c * 8 + x, r * 8 + y))
                        if v:
                            gfxtext._put(b, t * 32, x, y, v)
    return fn


def meta_edits(rom, meta, heads, nmeta):
    tiles = pool(rom, meta, heads, nmeta)
    out = []
    for h, (k, _) in enumerate(heads):
        cells = [[(FRAME[r][c] if FRAME[r][c] is not None else tiles[h * 20 + (r - 1) * 10 + c - 1])
                  for c in range(12)] for r in range(4)]
        for m in range(3):
            words = [0x1400 | cells[r][m * 4 + c] for r in range(4) for c in range(4)]
            out.append((meta + (k + m) * 32, b"".join(w.to_bytes(2, "little") for w in words)))
    return out
