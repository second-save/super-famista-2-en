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
        self.uses = {}
        for o in idx:
            for k in range(64):
                mt = rom[o + 2 * k] | rom[o + 2 * k + 1] << 8
                self.uses[mt] = self.uses.get(mt, 0) + 1

    def _at(self, s, r, c, editing=False):
        o = self.idx[s] + 2 * ((r // 4) * 8 + c // 4)
        mt = self.rom[o] | self.rom[o + 1] << 8
        assert not editing or self.uses[mt] == 1, f"metatile {mt:#x} (screen {s} row {r} col {c}) is shared"
        return mt * 32 + ((r % 4) * 4 + c % 4) * 2

    def get(self, s, r, c):
        o = self._at(s, r, c)
        return self.defs[o] | self.defs[o + 1] << 8

    def set(self, s, r, c, tile):
        o = self._at(s, r, c, editing=True)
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


# Headers: menu (screen 0, rows 2-3) and mode select (screen 2 = list $1F:C158, rows 6-7) share their tail tiles
# (を選んで下さい。). English: a private word (cols 10-14) + one shared "SELECT" (cols 15-21), as in SF1.
TAIL = ([0x05, 0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B], [0x1B, 0x1C, 0x1D, 0x1E, 0x1F, 0x20, 0x21])
WORDS = [(0, 2, "MENU", ([0x01, 0x02, 0x03, 0x04, 0x0C], [0x17, 0x18, 0x19, 0x1A, 0x22])),
         (2, 6, "MODE", ([0x2AB, 0x2AC, 0x2AD, 0x2AE, 0x0D], [0x2AF, 0x2B0, 0x23, 0x24, 0x25]))]


def menu(orig):
    meta = Meta(orig, MENU_IDX + (0x0FC158,), bytearray(decompress(orig, MENU_DEFS)[0]))
    for s, row, _, word in WORDS:
        for h in (0, 1):
            for c in range(4, 28):
                meta.set(s, row + h, c, word[h][c - 10] if 10 <= c <= 14 else TAIL[h][c - 15] if 15 <= c <= 21
                         else 0)
    # shared plain-bar tiles inside two label rects -> private copies (made in tiles()) of freed header tiles
    meta.set(0, 24, 6, 0x15)   # copy of $C4
    meta.set(1, 3, 11, 0x16)   # copy of $C4
    meta.set(1, 4, 11, 0x13)   # copy of $1C2
    tail = meta.rect(0, 2, 15, 3, 21)
    words = [(meta.rect(s, row, 10, row + 1, 14), text) for s, row, text, _ in WORDS]
    labels = [(meta.rect(s, r, c0, r + 2, c1), text, meta.rect(ts, tr, tc0, tr + 1, tc1),
               centred(text, c0, c1, tc0, tc1)) for (s, r, c0, c1), text, (ts, tr, tc0, tc1) in PANELS]

    def tiles(b):
        for t in span(0x01, 0x2B) + span(0x2AB, 0x2B0):
            erase(b, 0, [[t]], glyph=(1, 2), bg=0)
        draw(b, 0, tail, "SELECT", fill=1, outline=2, shadow=True, align="left", dx=1)   # 54 px of 56
        for rect, text in words:
            draw(b, 0, rect, text, fill=1, outline=2, shadow=True, align="right", dx=-1)  # 5 px word gap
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
