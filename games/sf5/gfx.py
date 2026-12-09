"""SF5 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf5.py.

edits(orig) -> {source offset of an LZ block: [edit functions]}; the build recompresses each block (in place if it
fits, else to the padded area) and repoints its immediate loaders. Screens' BG maps are 4x4 metatiles (SF2's Meta):
find the index list with tools/metafind.py from a `PROBE=1 tools/debug/sf5_scene.sh` dump.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "sf3"))
import gfxtext
import namefont
from famlz import decompress
from gfxtext import draw, erase
from sf2mod import load

Meta, span = load("gfx").Meta, load("gfx").span   # SF2's metatile map editor


def tall_mask(text, bold=True):
    """Condensed 12 px caps for narrow labels: the name font (tools/namefont.py) doubled vertically, emboldened 1 px
    right; 1 px between letters, a space is 3 px."""
    rows = [""] * 12
    for i, ch in enumerate(text):
        g = namefont.GLYPHS[ch][:6] if ch != " " else ["."] * 6
        if bold and ch != " ":
            g = ["".join("#" if r[x] == "#" or (x and r[x - 1] == "#") else "." for x in range(len(r))) + r[-1]
                 for r in g]
        for y in range(12):
            rows[y] += ("." if i else "") + g[y // 2]
    return rows


# Main menu (BG1 4bpp): tiles $C0:B000 (block grown to 512 tiles: the game uploads 4 x $1000 bytes anyway),
# defs $CD:90FD, index $B4:C1E2. Header メニュー選択 rows 1-2 cols 10-21 (tiles $01-$18): fill 1, edge 4, bg 3.
# Card labels: rows 12-13 / 24-25, 6 cells each, palette 7: fill 1 on bg 6.
MENU_TILES, MENU_DEFS, MENU_INDEX = 0x203000, 0x2690FD, 0x1A41E2
MENU_LABELS = [((12, 2), "1 GAME"), ((12, 9), "DREAM FA"), ((12, 16), "ALL-STAR"), ((12, 23), "VS OB"),   # 1戦勝負 夢のFA
               ((24, 3), "LEAGUE"), ((24, 10), "MULTI"), ((24, 17), "EDITOR"), ((24, 24), "OPTIONS")]
MENU_POOL = span(0xDF, 0x10E) + span(0x1D0, 0x1FF)


def menu(orig, out, metas):
    meta = metas.setdefault(MENU_DEFS, Meta(orig, (MENU_INDEX,), bytearray(decompress(orig, MENU_DEFS)[0])))
    head = meta.rect(0, 1, 10, 2, 21)
    pool, rects = list(MENU_POOL), []
    for (row, col), text in MENU_LABELS:
        for r in (row, row + 1):
            for c in range(col, col + 6):
                meta.set(0, r, c, pool.pop(0))
                meta.defs[meta._at(0, r, c) + 1] &= 0x3F   # no flips
        rects.append((meta.rect(0, row, col, row + 1, col + 5), text))

    def fn(b):
        gfxtext.BPP = 4
        b += bytes(0x4000 - len(b))   # tiles $1FD-$1FF
        erase(b, 0, head, glyph=(1, 2, 4), bg=3)
        draw(b, 0, head, "MENU SELECT", fill=1, outline=4, bold=False)
        for rect, text in rects:
            for t in {e & 0x3FF for r in rect for e in r}:
                b[t * 32:t * 32 + 32] = bytes(32)
                for y in range(8):
                    for x in range(8):
                        gfxtext._put(b, t * 32, x, y, 6)
            draw(b, 0, rect, text, fill=1, outline=6, mask=tall_mask(text))
    out.setdefault(MENU_TILES, []).append(fn)


def edits(orig):
    out, metas = {}, {}
    menu(orig, out, metas)
    for dsrc, meta in metas.items():
        def defs(b, meta=meta):
            b[:] = meta.defs
        out.setdefault(dsrc, []).append(defs)
    return out
