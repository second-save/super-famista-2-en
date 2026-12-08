"""SF2 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf2.py.

edits(orig) -> {source offset of an LZ block: function(block bytearray)}; the build recompresses each edited block
to expanded ROM and repoints its loaders. Screens whose BG map comes from the metatile expander ($04:9764: index
lists in raw ROM, 4x4 defs) get map edits through Meta, on the defs block.
Tile rectangles come from VRAM dumps: tools/mapgrid.py (map as tile numbers), `tools/gfxtext.py preview` (colours).
"""
from famlz import decompress
from gfxtext import draw, erase, text_mask


def span(a, b):
    return list(range(a, b + 1))


class Meta:
    """A map made of metatiles: index lists (raw ROM offsets, one per 32x32 screen) into a defs bytearray."""

    def __init__(self, rom, idx, defs):
        self.rom, self.idx, self.defs = rom, idx, defs

    def _at(self, s, r, c):
        o = self.idx[s] + 2 * ((r // 4) * 8 + c // 4)
        return (self.rom[o] | self.rom[o + 1] << 8) * 32 + ((r % 4) * 4 + c % 4) * 2

    def get(self, s, r, c):
        o = self._at(s, r, c)
        return self.defs[o] | self.defs[o + 1] << 8

    def set(self, s, r, c, tile):
        o = self._at(s, r, c)
        self.defs[o:o + 2] = ((self.get(s, r, c) & 0xFC00) | tile).to_bytes(2, "little")

    def rect(self, s, r0, c0, r1, c1):
        return [[self.get(s, r, c) for c in range(c0, c1 + 1)] for r in range(r0, r1 + 1)]


def copy_tile(b, dst, src):
    b[dst * 32:dst * 32 + 32] = b[src * 32:src * 32 + 32]


# ---- main menu: BG1 tiles LZ 0x090000 (tile n at n*32), map = metatiles idx $1F:C058 / $1F:C0D8, defs LZ $1A:C985.
# Header メニューを選んで下さい。 = tiles $01-$2B (rows 2-3; glyph 1, shadow 2, on 0). Panel labels sit in bars of
# 3 tile rows (fill 1, shading 3-6 on 2; the bar's own borders use 3-5 too: erase only px rows 3-17).
MENU_TILES, MENU_DEFS, MENU_IDX = 0x090000, 0x0D4985, (0x0FC058, 0x0FC0D8)
LABEL_GLYPH = (1, 3, 4, 5, 6)
# (screen, bar top row, first col, last col of the panel interior) and the English, with the text rect
# (screen, row, first col, last col): text is centred on the panel as far as the rect allows.
PANELS = [((0, 13, 3, 14), "LEAGUE", (0, 13, 5, 12)),
          ((0, 13, 17, 28), "HERO MODE", (0, 13, 17, 26)),
          ((0, 24, 3, 14), "ALL-STAR", (0, 24, 3, 12)),
          ((0, 24, 17, 28), "DRAFT", (0, 24, 19, 26)),
          ((1, 3, 3, 14), "PASSWORD", (1, 3, 4, 14))]


def centred(text, c0, c1, tc0, tc1, bold=True):
    """dx for draw(): centre text on cols c0..c1 while it stays inside the rect cols tc0..tc1."""
    mw = len(text_mask(text, bold=bold)[0])
    w = (tc1 - tc0 + 1) * 8
    x0 = (c0 + c1 + 1) * 4 - mw // 2 - tc0 * 8   # wanted left edge in rect px
    x0 = max(1, min(x0, w - mw - 1))
    return x0 - (w - mw) // 2


def menu(orig):
    meta = Meta(orig, MENU_IDX, bytearray(decompress(orig, MENU_DEFS)[0]))
    # the header gets one 18-tile rect (cols 7-24): tiles $01/$02 fill the two blank cells of row 2; the tiles
    # left outside it become free ($13 $14 $15 $16 $29-$2B)
    for r, c in ((2, 5), (2, 6), (3, 5), (3, 6), (2, 25), (2, 26), (3, 25), (3, 26), (3, 27)):
        meta.set(0, r, c, 0)
    meta.set(0, 2, 9, 0x01)
    meta.set(0, 2, 10, 0x02)
    # shared plain-bar tiles inside two text rects -> private copies (made in tiles())
    meta.set(0, 24, 6, 0x15)   # copy of $C4
    meta.set(1, 3, 11, 0x16)   # copy of $C4
    meta.set(1, 4, 11, 0x13)   # copy of $1C2
    header = meta.rect(0, 2, 7, 3, 24)
    labels = [(meta.rect(s, r, c0, r + 2, c1), text, meta.rect(ts, tr, tc0, tr + 1, tc1),
               centred(text, c0, c1, tc0, tc1)) for (s, r, c0, c1), text, (ts, tr, tc0, tc1) in PANELS]

    def tiles(b):
        for t in span(0x01, 0x2B):
            erase(b, 0, [[t]], glyph=(1, 2), bg=0)
        draw(b, 0, header, "MENU SELECT", fill=1, outline=2, shadow=True)
        copy_tile(b, 0x15, 0xC4)
        copy_tile(b, 0x16, 0xC4)
        copy_tile(b, 0x13, 0x1C2)
        for bar, text, rect, dx in labels:
            erase(b, 0, bar, glyph=LABEL_GLYPH, bg=2, ymin=3, ymax=18)
        for bar, text, rect, dx in labels:
            draw(b, 0, rect, text, fill=1, outline=4, dx=dx, dy=1)

    def defs(b):
        b[:] = meta.defs
    return {MENU_TILES: tiles, MENU_DEFS: defs}


def edits(orig):
    out = {}
    for screen in (menu,):
        for src, fn in screen(orig).items():
            assert src not in out, hex(src)
            out[src] = fn
    return out
