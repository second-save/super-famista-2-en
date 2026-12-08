"""SF2 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf2.py.

edits(orig) -> {source offset of an LZ block: function(block bytearray)}; the build recompresses each edited block
to expanded ROM and repoints its loaders. Screens whose BG map comes from the metatile expander ($04:9764: index
lists in raw ROM, 4x4 defs) get map edits through Meta, on the defs block.
Tile rectangles come from VRAM dumps: tools/mapgrid.py (map as tile numbers), `tools/gfxtext.py preview` (colours).
"""
from famlz import decompress
import gfxtext
from gfxtext import draw, erase, text_mask


def span(a, b):
    return list(range(a, b + 1))


class Meta:
    """A map made of metatiles: index lists (raw ROM offsets, one per 32x32 screen) into a defs bytearray."""

    def __init__(self, rom, idx, defs):
        self.rom, self.idx, self.defs = rom, idx, defs
        self.uses, self.patch = {}, {}   # patch: index word offset -> private metatile (see own)
        for o in idx:
            for k in range(64):
                mt = rom[o + 2 * k] | rom[o + 2 * k + 1] << 8
                self.uses[mt] = self.uses.get(mt, 0) + 1

    def _at(self, s, r, c, editing=False):
        o = self.idx[s] + 2 * ((r // 4) * 8 + c // 4)
        mt = self.patch.get(o, self.rom[o] | self.rom[o + 1] << 8)
        assert not editing or self.uses[mt] == 1, f"metatile {mt:#x} (screen {s} row {r} col {c}) is shared"
        return mt * 32 + ((r % 4) * 4 + c % 4) * 2

    def own(self, s, r, c):
        """Give the cell's index entry a private copy of its metatile, appended to defs (the defs block may serve
        other screens too). Returns the raw index edit (offset, bytes)."""
        o = self.idx[s] + 2 * ((r // 4) * 8 + c // 4)
        if o not in self.patch:
            mt = self.rom[o] | self.rom[o + 1] << 8
            self.patch[o] = len(self.defs) // 32
            self.uses[self.patch[o]] = 1
            self.defs += self.defs[mt * 32:mt * 32 + 32]
        return o, self.patch[o].to_bytes(2, "little")

    def get(self, s, r, c):
        o = self._at(s, r, c)
        return self.defs[o] | self.defs[o + 1] << 8

    def set(self, s, r, c, tile):
        o = self._at(s, r, c, editing=True)
        self.defs[o:o + 2] = ((self.get(s, r, c) & 0xFC00) | tile).to_bytes(2, "little")

    def rect(self, s, r0, c0, r1, c1):
        return [[self.get(s, r, c) for c in range(c0, c1 + 1)] for r in range(r0, r1 + 1)]


def retitle(meta, s, row, clear, rect, pool):
    """A 2-row header: cells of cols clear=(a, b) on rows row/row+1 -> blank, then rect=(c0, c1) gets tiles
    from pool (row-major). Returns the rect's entries for draw()."""
    tiles = list(pool)
    for h in (0, 1):
        for c in range(clear[0], clear[1] + 1):
            meta.set(s, row + h, c, tiles.pop(0) if rect[0] <= c <= rect[1] else 0)
    return meta.rect(s, row, rect[0], row + 1, rect[1])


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
        # the original's glyphs: 2 = white fill, 1 = dark shadow
        draw(b, 0, tail, "SELECT", fill=2, outline=1, shadow=True, align="left", dx=1)   # 54 px of 56
        for rect, text in words:
            draw(b, 0, rect, text, fill=2, outline=1, shadow=True, align="right", dx=-1)  # 5 px word gap
        copy_tile(b, 0x15, 0xC4)
        copy_tile(b, 0x16, 0xC4)
        copy_tile(b, 0x13, 0x1C2)
        for bar, text, rect, dx in labels:
            erase(b, 0, bar, glyph=LABEL_GLYPH, bg=2, ymin=3, ymax=18)
        for bar, text, rect, dx in labels:
            draw(b, 0, rect, text, fill=1, outline=4, dx=dx, dy=1)
        for cells, word, left in SIGNS:
            sign(b, cells, word, left)

    def defs(b):
        b[:] = meta.defs
    return {MENU_TILES: tiles, MENU_DEFS: defs}


# 1P vs 2P picture: two cheer signs 楽勝 / 不敗, 16x40 each (2 x 5 tiles of MENU_TILES), ink 4 on white 6 in rows
# 1-32, x 0-12 (left sign) / 3-15 (right; the frame is on the other side). English: two stacked capitals.
SIGNS = [([[0x2BA, 0x2BB], [0x2CA, 0x2CB], [0x2DE, 0x2DF], [0x2F2, 0x2F3], [0x307, 0x308]], "GO", 0),
         ([[0x2BF, 0x2C0], [0x2D2, 0x2D3], [0x2E5, 0x2E6], [0x2F9, 0x2FA], [0x310, 0x311]], "#1", 3)]


def sign(b, cells, word, left):
    import gfxtext

    def at(x, y):
        return cells[y // 8][x // 8] * 32, x % 8, y % 8
    for y in range(1, 33):
        for x in range(left, left + 13):
            if gfxtext._get(b, *at(x, y)) == 4:
                gfxtext._put(b, *at(x, y), 6)
    y0 = 1 + (32 - (10 * len(word) + 3 * (len(word) - 1))) // 2
    for ch in word:
        g = gfxtext.bdf()[ch][2:12]                                   # not bold: a bold G reads as 6
        x0 = left + (13 - len(g[0])) // 2
        for dy, row in enumerate(g):
            for dx, c in enumerate(row):
                if c == "#":
                    gfxtext._put(b, *at(x0 + dx, y0 + dy), 4)
        y0 += 13


# ---- OPTIONS: labels on BG1 (tiles LZ 0x0DF17D, map = metatiles idx $1F:F59B, raw defs $1E:E0F5; glyph 7 with a
# dark shadow 13 on 0), values = 16x16 sprites (LZ $0F:8712 = OBJ tiles $100-$1FF; fill 1, shadow 2 on 0).
OPT_TILES, OPT_DEFS, OPT_IDX, OPT_SPR = 0x0DF17D, 0x0F60F5, 0x0FF59B, 0x078712
OPT_LABELS = [(7, "INNINGS"), (10, "ERRORS"), (13, "MERCY"), (16, "P1", "AUTO"), (19, "P2", "AUTO"), (22, "SOUND")]
OPT_AREA = (6, 24, 4, 16)          # rows, cols of the label column (the value boxes start at col 17)
OPT_RIGHT = 15                     # labels end at this col
OPT_VALUES = [([0x12C], "INN"), ([0x12E], "RUN"), ([0x124, 0x126], "ON"), ([0x128, 0x12A], "OFF"),
              ([0x140, 0x142, 0x144, 0x146, 0x148], "FIELD+RUN"), ([0x160, 0x162, 0x164, 0x166], "RUNNING"),
              ([0x168, 0x16A, 0x16C, 0x16E], "FIELDING"), ([0x180, 0x182, 0x184, 0x186], "STEREO"),
              ([0x188, 0x18A, 0x18C, 0x18E], "MONO")]


def sprite_rows(sprites):
    return [[t + d for t in sprites for d in (0, 1)], [t + 16 + d for t in sprites for d in (0, 1)]]


def small_text(b, delta, rows, text, ink, top):
    """The name font's capitals (tools/namefont.py, 6 px tall) centred in the rect, from pixel row top."""
    import gfxtext
    import namefont
    where = {(px, py): (t * 32 - delta, x, y) for px, py, t, x, y in gfxtext._pixels(rows)}
    w = sum(len(namefont.GLYPHS[c][0]) for c in text) + len(text) - 1
    x = (len(rows[0]) * 8 - w) // 2
    for c in text:
        g = namefont.GLYPHS[c]
        for yy, row in enumerate(g[:6]):
            for dx, p in enumerate(row):
                if p == "#":
                    gfxtext._put(b, *where[x + dx, top + yy], ink)
        x += len(g[0]) + 1


def options(orig):
    n = max(orig[OPT_IDX + 2 * k] | orig[OPT_IDX + 2 * k + 1] << 8 for k in range(64)) + 1
    meta = Meta(orig, (OPT_IDX,), bytearray(orig[OPT_DEFS:OPT_DEFS + n * 32]))
    r0, r1, c0, c1 = OPT_AREA
    own = {(r, c) for r in range(r0, r1) for c in range(c0, c1 + 1)}
    inside = {meta.get(0, r, c) & 0x3FF for r, c in own}
    outside = {meta.get(0, r, c) & 0x3FF for r in range(32) for c in range(32) if (r, c) not in own}
    pool = sorted(inside - outside - {0})
    rects, taken, shared = [], set(), {}
    for row, *words in OPT_LABELS:
        right = OPT_RIGHT
        for k, text in enumerate(reversed(words)):   # last word first, right-aligned; a word used twice is shared
            cols = (len(text_mask(text)[0]) + 2 + 7) // 8
            if text not in shared:
                tiles = [pool.pop(0) for _ in range(2 * cols)]
                shared[text] = tiles
                rects.append(([tiles[:cols], tiles[cols:]], text, -2 if k else 1))  # -2: the word gap
            tiles = shared[text]
            for h in (0, 1):
                for i in range(cols):
                    meta.set(0, row + h, right - cols + 1 + i, tiles[h * cols + i])
                    taken.add((row + h, right - cols + 1 + i))
            right -= cols
    for r, c in sorted(own - taken):
        meta.set(0, r, c, 0)

    def tiles(b):
        for t in sorted(inside - outside - {0}):
            b[t * 32:t * 32 + 32] = bytes(32)
        for rows, text, dx in rects:
            draw(b, 0, rows, text, fill=7, outline=13, shadow=True, align="right", dx=dx)

    def sprites(b):
        for spr, text in OPT_VALUES:
            rows = sprite_rows(spr)
            for t in sum(rows, []):
                erase(b, 0x2000, [[t]], glyph=(1, 2), bg=0)
            if len(spr) == 1:
                small_text(b, 0x2000, rows, text, ink=1, top=5)
            else:
                draw(b, 0x2000, rows, text, fill=1, outline=2, shadow=True,
                     bold=len(text_mask(text)[0]) + 2 <= 16 * len(spr) - 4)
    return {OPT_TILES: tiles, OPT_SPR: sprites}, {OPT_DEFS: bytes(meta.defs)}


# ---- team select: BG1 tiles LZ $13:C564, map = metatiles idx $1F:EC9B, defs LZ $1E:D62B. Header チームを選んで
# 下さい。 = rows 1-2, cols 6-26 (tiles $04-$15, $1B-$2E; glyph 1, shadow 15 on 0), between the 1P and COM tags.
TEAM_TILES, TEAM_DEFS, TEAM_IDX = 0x09C564, 0x0F562B, 0x0FEC9B


def team_select(orig):
    meta = Meta(orig, (TEAM_IDX,), bytearray(decompress(orig, TEAM_DEFS)[0]))
    pool = span(0x04, 0x15) + span(0x1B, 0x2E)
    rect = retitle(meta, 0, 1, (6, 26), (10, 22), pool)

    def tiles(b):
        for t in pool:
            erase(b, 0, [[t]], glyph=(1, 15), bg=0)
        draw(b, 0, rect, "TEAM SELECT", fill=1, outline=15, shadow=True)

    def defs(b):
        b[:] = meta.defs
    return {TEAM_TILES: tiles, TEAM_DEFS: defs, TEAM_SPR: plates, TEAM_CAPTIONS: captions}


# 先 / 後 plates (bat first / second): 32x16 sprites in LZ $0E:BBCB (tile t at t*32; glyph 11 shaded 12 and
# stripes 10 on 9, border rows/cols kept).
TEAM_SPR = 0x073BCB
PLATES = [([0x24, 0x26], "AWAY"), ([0x28, 0x2A], "HOME")]


# Team captions beside the chosen team: BG3 2bpp block LZ $1A:8CC0, caption k = tiles 12k.. (6 top, 6 bottom),
# 48x16, fill 3 outlined 1 on 0. Name font capitals, doubled in height, or two plain lines.
TEAM_CAPTIONS = 0x0D0CC0
CAPTIONS = ["ALL/PACIFIC", "ALL/CENTRAL", "DRAGONS", "CARP", "SWALLOWS", "BUFFALOES", "GIANTS", "BAYSTARS",
            "MARINES", "BLUE WAVE", "LIONS", "FIGHTERS", "TIGERS", "HAWKS", "NAMCO/STARS",
            "RUNNERS",   # アッシーズ: the speed team (足)
            "SLUGGERS",  # カットバス: the hitting team (かっとばす)
            "MISFITS"]   # ヤクタターズ: uneven abilities (役立たず)


def caption_px(text, w=48, h=16):
    import namefont
    px = [[0] * w for _ in range(h)]

    def line(s, top, scale):
        width = sum(len(namefont.GLYPHS[c][0]) for c in s) + len(s) - 1
        assert width + 2 <= w, (text, s, width)
        x = (w - width) // 2
        for c in s:
            g = namefont.GLYPHS[c]
            for y, row in enumerate(g[:6]):
                for dx, p in enumerate(row):
                    if p == "#":
                        for k in range(scale):
                            px[top + y * scale + k][x + dx] = 3
            x += len(g[0]) + 1
    if "/" in text:
        a, b = text.split("/")
        line(a, 1, 1)
        line(b, 9, 1)
    else:
        line(text, 2, 2)
    for y in range(h):
        for x in range(w):
            if px[y][x] == 0 and any(0 <= y + j < h and 0 <= x + i < w and px[y + j][x + i] == 3
                                     for j in (-1, 0, 1) for i in (-1, 0, 1)):
                px[y][x] = 1
    return px


def captions(b):
    for k, text in enumerate(CAPTIONS):
        px = caption_px(text)
        for h in (0, 1):
            for c in range(6):
                o = (12 * k + h * 6 + c) * 16
                for y in range(8):
                    row = px[h * 8 + y][c * 8:c * 8 + 8]
                    b[o + 2 * y] = sum((v & 1) << (7 - x) for x, v in enumerate(row))
                    b[o + 2 * y + 1] = sum((v >> 1) << (7 - x) for x, v in enumerate(row))


def plates(b):
    import gfxtext
    for spr, text in PLATES:
        rows = sprite_rows(spr)
        for px, py, t, x, y in gfxtext._pixels(rows):
            if 2 <= px <= 29 and 2 <= py <= 13 and gfxtext._get(b, t * 32, x, y) in (10, 11, 12):
                gfxtext._put(b, t * 32, x, y, 9)
        small_text(b, 0, rows, text, ink=12, top=5)


def own_rect(meta, s, r0, r1, c0, c1, pool, spare):
    """Give every cell of the rect a private tile: cells holding a tile not in pool (or a repeat) get a spare
    (a tile no cell uses any more), which must first receive a copy of the old tile (returned as (new, old))."""
    spare = list(spare)
    copies, seen = [], set()
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            t = meta.get(s, r, c) & 0x3FF
            if t not in pool or t in seen:
                new = spare.pop(0)
                copies.append((new, t))
                meta.set(s, r, c, new)
                t = new
            seen.add(t)
    return meta.rect(s, r0, c0, r1, c1), copies


# ---- stadium select: mode 4, BG1 8bpp tiles LZ $10:8C00 (tile n at n*64), map = metatiles idx $1F:F61B, raw defs
# $1E:A6CC. Header 球場を選んで下さい。 rows 2-3 (glyph 1, shadow 19) over the namco pattern.
STAD_TILES, STAD_DEFS, STAD_IDX = 0x080C00, 0x0F26CC, 0x0FF61B


def stadium(orig):
    import gfxtext
    n = max(orig[STAD_IDX + 2 * k] | orig[STAD_IDX + 2 * k + 1] << 8 for k in range(64)) + 1
    meta = Meta(orig, (STAD_IDX,), bytearray(orig[STAD_DEFS:STAD_DEFS + n * 32]))
    head = {meta.get(0, r, c) & 0x3FF for r in (2, 3) for c in range(7, 27)}
    rest = {meta.get(0, r, c) & 0x3FF for r in range(32) for c in range(32) if not (r in (2, 3) and 7 <= c <= 26)}
    pool = sorted(head - rest)
    # row 4 holds the kanji's shadow in a few private tiles ($48, $49)
    below = [t for t in {meta.get(0, 4, c) & 0x3FF for c in range(7, 27)}
             if sum(meta.get(0, r, c) & 0x3FF == t for r in range(32) for c in range(32)) == 1]
    gfxtext.BPP = 8
    try:
        blk = bytearray(decompress(orig, STAD_TILES)[0])
        for t in pool:
            erase(blk, 0, [[t]], glyph=(1, 19), bg=None)
    finally:
        gfxtext.BPP = 4
    # header cells outside the text whose tile is blank once erased -> tile 0; their tiles become spares
    c0, c1 = 8, 24
    spare = []
    for r in (2, 3):
        for c in list(range(7, c0)) + list(range(c1 + 1, 27)):
            t = meta.get(0, r, c) & 0x3FF
            if t in pool and blk[t * 64:t * 64 + 64] == blk[:64]:
                meta.set(0, r, c, 0)
                spare.append(t)
    rect, copies = own_rect(meta, 0, 2, 3, c0, c1, pool, spare)

    def tiles(b):
        gfxtext.BPP = 8
        try:
            for t in pool + below:
                erase(b, 0, [[t]], glyph=(1, 19), bg=None)
            for new, old in copies:
                b[new * 64:new * 64 + 64] = b[old * 64:old * 64 + 64]
            draw(b, 0, rect, "STADIUM SELECT", fill=1, outline=19, shadow=True)
        finally:
            gfxtext.BPP = 4
    return {STAD_TILES: tiles, STAD_SPR[0]: stadium_names(0), STAD_SPR[1]: stadium_names(1)}, \
        {STAD_DEFS: bytes(meta.defs)}


# ---- all-star team select: mode 4, BG1 8bpp tiles LZ AS_TILES (tile n at n*64), metatile defs LZ AS_DEFS, index
# lists AS_IDX (left / right 32x32 maps). Header チームを選んで下さい。 = screen 0 rows 4-5, cols 6-25 (glyph 113,
# shadow 114 over the namco pattern).
AS_TILES, AS_DEFS, AS_IDX = 0x0AC165, 0x0DDFE0, (0x0FE138, 0x0FE1B8)


def allstar_header(orig):
    meta = Meta(orig, AS_IDX, bytearray(decompress(orig, AS_DEFS)[0]))
    r0, r1, c0, c1 = 4, 5, 6, 26   # 。 in col 26
    head = {meta.get(0, r, c) & 0x3FF for r in (r0, r1) for c in range(c0, c1 + 1)}
    rest = {meta.get(s, r, c) & 0x3FF for s in (0, 1) for r in range(32) for c in range(32)
            if not (s == 0 and r0 <= r <= r1 and c0 <= c <= c1)}
    pool = sorted(head - rest)
    raw = dict(meta.own(0, r, c) for r in (r0, r1) for c in range(c0, c1 + 1))
    n = len(decompress(orig, AS_TILES)[0]) // 64
    rect, copies = own_rect(meta, 0, r0, r1, c0, c1, pool, range(n, 512))   # the game DMAs 512 tiles

    def tiles(b):
        if copies:
            b += bytes(64 * (max(new for new, _ in copies) + 1 - n))
        gfxtext.BPP = 8
        try:
            for new, old in copies:
                b[new * 64:new * 64 + 64] = b[old * 64:old * 64 + 64]
            for t in pool + [new for new, _ in copies]:
                erase(b, 0, [[t]], glyph=(113, 114), bg=None)
            draw(b, 0, rect, "TEAM SELECT", fill=113, outline=114, shadow=True)
        finally:
            gfxtext.BPP = 4

    def defs(b):
        b[:] = meta.defs
    return {AS_TILES: tiles, AS_DEFS: defs}, raw


# ---- all-star fan vote: BG1 tiles LZ VOTE_TILES (288, tile n at n*32; the game DMAs 640, so new tiles go from 288),
# raw metatile defs VOTE_DEFS (54, this screen's own), index VOTE_IDX. Header オールスターファン投票 = rows 2-3
# cols 5-26 (+ descenders in row 4), fill 7 shadow 14 on 0. 持ち票 = tiles $7C-$7F (+ px rows 6-7 of $70-$73),
# ink 7 on 15. Centre plates: sprites LZ VOTE_PLATES, plate k = 32x32 from 16x16 sprites at tile
# (k//2)*32 + (k%2)*8 (+0, +2, +4, +6); glyph 7 lit 8 on 4 (x/y 4-27). 票 = BG3 tile VOTE_MARK of LIST_SHEET.
VOTE_TILES, VOTE_DEFS, VOTE_PLATES, VOTE_MARK = 0x0B6B4C, 0x0D0000, 0x072633, 0xEB
VOTE_IDX = (0x0FBED8, 0x0FBF58, 0x0FBFD8)   # vote, manager-picks results (two maps); metatiles 0-53 / 54-101
VOTE_POS = ["P", "C", "1B", "2B", "3B", "SS", "LF", "CF", "RF", "RP", "BN"]   # 控え投手 / 控え野手 = RP / BN
VOTE_HEADS = [   # (screen, first of 2 rows, first col, last col, text, rows of kana marks / descenders to blank)
    (0, 2, 5, 26, "ALL-STAR FAN VOTE", (4,)),             # オールスターファン投票
    (1, 2, 4, 27, "ALL-STAR MANAGER PICKS", (1,)),        # オールスター監督すいせん
    (1, 5, 12, 19, "RESULTS", (4,)),                      # 結果発表
]
VOTE_HEADS += [(2,) + h[1:] for h in VOTE_HEADS if h[0] == 1]   # the second map redraws the same header


def vote_screen(orig):
    n = max(orig[i + 2 * k] | orig[i + 2 * k + 1] << 8 for i in VOTE_IDX for k in range(64)) + 1
    meta = Meta(orig, VOTE_IDX, bytearray(orig[VOTE_DEFS:VOTE_DEFS + n * 32]))
    nxt = len(decompress(orig, VOTE_TILES)[0]) // 32
    heads = {}
    for s, r0, c0, c1, text, blank in VOTE_HEADS:
        w = c1 - c0 + 1
        if (r0, c0, text) not in heads:
            heads[r0, c0, text] = [list(range(nxt, nxt + w)), list(range(nxt + w, nxt + 2 * w))]
            nxt += 2 * w
        rows = heads[r0, c0, text]
        for r, tiles in [(r0, rows[0]), (r0 + 1, rows[1])] + [(r, [0] * w) for r in blank]:
            for c, t in zip(range(c0, c1 + 1), tiles):
                if meta.get(s, r, c) & 0x3FF == t:
                    continue   # already blank (some of those metatiles are shared)
                d = meta._at(s, r, c, editing=True)
                meta.defs[d:d + 2] = ((meta.get(s, r, c) & 0x3C00) | t).to_bytes(2, "little")
    # results page 1: position plates 投手 .. 右翼手 at rows 9 + 2k, cols 14-17 (shared tiles such as 手): fresh
    # tiles, copies of the 投手 plate (tiles $C7-$CA over $D3-$D6) with the glyph (7 on 11) erased.
    pos_plates = []
    for k, text in enumerate(VOTE_POS[:9]):
        rows = [list(range(nxt, nxt + 4)), list(range(nxt + 4, nxt + 8))]
        nxt += 8
        pos_plates.append((rows, text))
        for h in (0, 1):
            for i in range(4):
                d = meta._at(1, 9 + 2 * k + h, 14 + i, editing=True)
                meta.defs[d:d + 2] = ((meta.get(1, 9 + 2 * k + h, 14 + i) & 0x3C00) | rows[h][i]).to_bytes(2, "little")
    assert nxt <= 640, nxt   # the game DMAs 640 tiles

    def tiles(b):
        b += bytes(32 * nxt - len(b))
        for (_, _, text), rows in heads.items():
            draw(b, 0, rows, text, fill=7, outline=14, shadow=True)
        for rows, text in pos_plates:
            for new, old in zip(rows[0] + rows[1], [0xC7, 0xC8, 0xC9, 0xCA, 0xD3, 0xD4, 0xD5, 0xD6]):
                b[new * 32:new * 32 + 32] = b[old * 32:old * 32 + 32]
            erase(b, 0, rows, glyph=(7,), bg=11)
            draw(b, 0, rows, text, fill=7, outline=11)
        for t in range(0x70, 0x74):
            for y in (6, 7):
                for x in range(8):
                    if gfxtext._get(b, t * 32, x, y) == 7:
                        gfxtext._put(b, t * 32, x, y, 15)
        bar = [[0x7C, 0x7D, 0x7E, 0x7F]]
        erase(b, 0, bar, glyph=(7,), bg=15)
        small_text(b, 0, bar, "LEFT", ink=7, top=0)

    def plates(b):
        for k, text in enumerate(VOTE_POS):
            t0 = (k // 2) * 32 + (k % 2) * 8
            rect = [[t0 + q2 + q + 16 * h + i for q in (0, 2) for i in (0, 1)] for q2 in (0, 4) for h in (0, 1)]
            for px, py, t, x, y in gfxtext._pixels(rect):
                if 4 <= px <= 27 and 4 <= py <= 27 and gfxtext._get(b, t * 32, x, y) in (7, 8):
                    gfxtext._put(b, t * 32, x, y, 4)
            draw(b, 0, rect, text, fill=7, outline=8, shadow=True)
    return {VOTE_TILES: tiles, VOTE_PLATES: plates}, {VOTE_DEFS: bytes(meta.defs)}


# ---- draft round header: BG1 tiles LZ DRAFT_TILES (tile n at n*32), metatile defs LZ DRAFT_DEFS, index DRAFT_IDX.
# 第 = cols 7-8 rows 4-6, the round number a sprite at cols 9-10, 巡を開始します。 = cols 11-25 rows 5-6; ink 1 shadow 7
# on 0. English "ROUND <n> BEGINS.": ROUND in cols 3-8 and BEGINS. in cols 11-18, both rows 5-6, the tiles taken
# from the Japanese (第 and cols 19-25 become free).
DRAFT_TILES, DRAFT_DEFS, DRAFT_IDX = 0x0BC344, 0x0F8CAE, 0x0FEC1B


def draft_header(orig):
    meta = Meta(orig, (DRAFT_IDX,), bytearray(decompress(orig, DRAFT_DEFS)[0]))
    word = lambda r, c: meta.get(0, r, c) & 0x3FF
    free = [word(r, c) for r in (4, 5, 6) for c in (7, 8)] + [word(r, c) for r in (5, 6) for c in range(19, 26)]
    left = [[free.pop(0) for _ in range(6)] for _ in (5, 6)]
    right = [[word(r, c) for c in range(11, 19)] for r in (5, 6)]
    # centred: ROUND cols 8-13, the digit sprite at x 112 (was 72: object record $00:98A2, copied by $03:8252), BEGINS.
    # cols 16-23
    raw = {0x0018AA: (112).to_bytes(2, "little")}
    assert orig[0x0018A2:0x0018AE] == bytes.fromhex("17e100006eb228004800003c")
    cells = {(r, c): 0 for r in (5, 6) for c in range(3, 26)}
    cells.update({(r, c): left[r - 5][c - 8] for r in (5, 6) for c in range(8, 14)})
    cells.update({(r, c): right[r - 5][c - 16] for r in (5, 6) for c in range(16, 24)})
    cells.update({(4, c): 0 for c in (7, 8)})
    for (r, c), t in cells.items():
        if meta.get(0, r, c) & 0x3FF == t:
            continue
        o, w = meta.own(0, r, c)
        raw[o] = w
        d = meta._at(0, r, c, editing=True)
        meta.defs[d:d + 2] = ((meta.get(0, r, c) & 0x3C00) | t).to_bytes(2, "little")

    def tiles(b):
        for rows in (left, right):
            for t in sum(rows, []):
                b[t * 32:t * 32 + 32] = bytes(32)
        draw(b, 0, left, "ROUND", fill=1, outline=7, shadow=True, align="right")
        draw(b, 0, right, "BEGINS.", fill=1, outline=7, shadow=True, align="left")

    def defs(b):
        b[:] = meta.defs
    return {DRAFT_TILES: tiles, DRAFT_DEFS: defs, DRAFT_SPR: draft_sprites}, raw


# ---- draft lottery header 封筒を選んで下さい。: BG1 tiles LZ LOT_TILES, raw metatile defs LOT_DEFS (this screen's
# own), index LOT_IDX. Rows 6-7: tiles $0F-$20 in cols 7-24 / $21-$2C cols 7-18, blank col 19, $2D-$32 cols 20-25;
# $32 (。's bottom) moves to col 19 so cols 7-24 are one 18x2 rect. Ink 1, shadow 2 on 0.
LOT_TILES, LOT_DEFS, LOT_IDX, LOT_N = 0x0DE8CD, 0x0F452A, 0x0FF49B, 48


def lottery_header(orig):
    meta = Meta(orig, (LOT_IDX,), bytearray(orig[LOT_DEFS:LOT_DEFS + LOT_N * 32]))
    meta.set(0, 7, 19, 0x32)
    meta.set(0, 7, 25, 0x00)
    rows = meta.rect(0, 6, 7, 7, 24)

    def tiles(b):
        erase(b, 0, rows, glyph=(1, 2), bg=0)
        draw(b, 0, rows, "Choose an envelope.", fill=1, outline=2, shadow=True, bold=False)
    return {LOT_TILES: tiles, CARD_SHEET: win_card}, {LOT_DEFS: bytes(meta.defs)}


# ---- draft result header この選手を獲得しました。: BG1 tiles LZ SIGN_TILES, metatile defs LZ SIGN_DEFS, index SIGN_IDX.
# Rows 1-2: row 1 = $01-$0F cols 5-19, blank 20, $10-$12 cols 21-23, blank 24, $13/$14 cols 25-26; row 2 = $15-$2B
# cols 5-27. $14 and $2B move into the row-1 gaps: cols 5-25 become one 21x2 rect. Ink 1, shadow 2 on 0.
SIGN_TILES, SIGN_DEFS, SIGN_IDX = 0x0F77BE, 0x097F19, 0x0FD838


def signed_header(orig):
    meta = Meta(orig, (SIGN_IDX,), bytearray(decompress(orig, SIGN_DEFS)[0]))
    for r, c, t in ((1, 20, 0x14), (1, 24, 0x2B), (1, 26, 0), (2, 26, 0), (2, 27, 0)):   # (2, 26) = 。's bottom
        meta.set(0, r, c, t)
    rows = meta.rect(0, 1, 5, 2, 25)

    def tiles(b):
        erase(b, 0, rows, glyph=(1, 2), bg=0)
        draw(b, 0, rows, "You signed this player.", fill=1, outline=2, shadow=True, bold=False)

    def defs(b):
        b[:] = meta.defs
    return {SIGN_TILES: tiles, SIGN_DEFS: defs}


# ---- draft lottery winning card: OBJ sheet LZ CARD_SHEET loaded at OBJ tile $40; the 32x32 card = 16x16 cells $60
# $62 / $64 $66. 当 (red 4 on orange $A, circle inside x 5-17, rows 12-19) -> "WIN" (x 6-17, rows 13-18).
CARD_SHEET = 0x07ADC9
WIN = ["#...#.#.#..#",
       "#...#.#.##.#",
       "#.#.#.#.##.#",
       "#.#.#.#.#.##",
       "##.##.#.#.##",
       "#...#.#.#..#"]


def win_card(b):
    import gfxtext

    def at(x, y):
        t = (0x60, 0x62, 0x64, 0x66)[(y // 16) * 2 + x // 16] + (x % 16) // 8 + ((y % 16) // 8) * 16
        return (t - 0x40) * 32, x % 8, y % 8
    for y in range(12, 20):                 # 当 only (the card around the circle is red 4 too)
        for x in range(6, 17):
            if gfxtext._get(b, *at(x, y)) == 4:
                gfxtext._put(b, *at(x, y), 0xA)
    for dy, row in enumerate(WIN):
        for dx, ch in enumerate(row):
            if ch == "#":
                gfxtext._put(b, *at(6 + dx, 13 + dy), 4)


# ---- scoreboard inning numbers 一..十: mode-7 chr LZ SB_M7 (8bpp linear, tile t at t*64), map row 32 = tiles
# SB_INN (20 tiles, 16 px per inning), glyph 33 on 44, rows 1-6. -> 1..10 in a 4x6 digit font.
SB_M7 = 0x0E2E60
SB_INN = list(range(0x71, 0x7B)) + list(range(0x93, 0x9D))
DIGITS = {"1": [".#.", "##.", ".#.", ".#.", ".#.", "###"],
          "2": ["###.", "...#", "...#", ".##.", "#...", "####"],
          "3": ["###.", "...#", ".##.", "...#", "...#", "###."],
          "4": ["#..#", "#..#", "#..#", "####", "...#", "...#"],
          "5": ["####", "#...", "###.", "...#", "...#", "###."],
          "6": [".##.", "#...", "###.", "#..#", "#..#", ".##."],
          "7": ["####", "...#", "..#.", "..#.", ".#..", ".#.."],
          "8": [".##.", "#..#", ".##.", "#..#", "#..#", ".##."],
          "9": [".##.", "#..#", "#..#", ".###", "...#", ".##."],
          "0": [".##.", "#..#", "#..#", "#..#", "#..#", ".##."]}


def innings(put, h, ink, bg, scale, top):
    """Paint the 160 x h strip bg, then 1..10 centred in 16 px slots, the 4x6 digits scaled by `scale`."""
    for x in range(160):
        for y in range(h):
            put(x, y, bg)
    for k in range(10):
        glyphs = [DIGITS[ch] for ch in str(k + 1)]
        w = scale * (sum(len(g[0]) for g in glyphs) + len(glyphs) - 1)
        x0 = 16 * k + 8 - w // 2
        for g in glyphs:
            for y, row in enumerate(g):
                for dx, ch in enumerate(row):
                    if ch == "#":
                        for a in range(scale):
                            for c in range(scale):
                                put(x0 + scale * dx + a, top + scale * y + c, ink)
            x0 += scale * (len(g[0]) + 1)


def scoreboard_innings(b):
    def put(x, y, v):
        b[SB_INN[x // 8] * 64 + y * 8 + x % 8] = v
    innings(put, 8, 33, 44, 1, 1)


# Rokkosan (stadium 1) scoreboard: chr LZ RK_M7, map from raw metatile defs RK_DEFS (mode-7 words, low byte =
# tile) with index lists RK_IDX (cols 0-31 / 32-63). 一..十 = rows 28-29, cols 22-41, 51 on 49, 2 px strokes;
# two cells repeat a tile ($1D, $45): they get fresh tiles 172/173 (the block is 172 tiles, the game DMAs 256 and
# the next block lands at tile 182).
RK_M7, RK_DEFS, RK_IDX = 0x0E084B, 0x0CBEA3, (0x0FAC5A, 0x0FACDA)


def rokkosan(orig):
    n = max(orig[o + 2 * k] | orig[o + 2 * k + 1] << 8 for o in RK_IDX for k in range(64)) + 1
    meta = Meta(orig, RK_IDX, bytearray(orig[RK_DEFS:RK_DEFS + n * 32]))
    cells, seen, fresh = {}, set(), iter((172, 173))
    for r in (28, 29):
        for c in range(22, 42):
            t = meta.get(c // 32, r, c % 32) & 0xFF
            if t in seen:
                t = next(fresh)
                meta.set(c // 32, r, c % 32, t)
            seen.add(t)
            cells[r, c] = t

    def tiles(b):
        b += bytes(max(0, 174 * 64 - len(b)))

        def put(x, y, v):
            b[cells[28 + y // 8, 22 + x // 8] * 64 + (y % 8) * 8 + x % 8] = v
        innings(put, 16, 51, 49, 2, 2)
    return {RK_M7: (tiles, (0x006670,))}, {RK_DEFS: bytes(meta.defs)}


# ---- draft sprite captions: LZ DRAFT_SPR, 16x16 cells, 8 per row (16 tiles per row); text 4, shadow 5 on 0 (the
# yellow digits 1/2 are 14/15 and stay). Same sheet as SF1's (games/sf1/gfx.py DRAFT_PHRASES).
DRAFT_SPR = 0x070E2F
DRAFT_PHRASES = [
    ([(x, 0) for x in range(8)], "Draft Results"),                                  # ドラフト結果発表
    ([(x, 1) for x in range(8)] + [(x, 2) for x in range(3)], "Choose your pick"),  # 指名選手を選んで下さい。
    ([(x, 2) for x in range(3, 8)] + [(x, 3) for x in range(7)], "Choose another player"),  # はずれ選手を..
    ([(x, 4) for x in range(4)], "Round"),                                         # ドラフト (1)
    ([(5, 4), (6, 4), (7, 4), (0, 5), (1, 5), (2, 5)], "Picks"),                   # 位選手リスト
]


def draft_sprites(b):
    for cells, text in DRAFT_PHRASES:
        rows = [[(2 * cy + r) * 16 + 2 * cx + k for cx, cy in cells for k in (0, 1)] for r in (0, 1)]
        erase(b, 0, rows, glyph=(4, 5, 2), bg=0)
        draw(b, 0, rows, text, fill=4, outline=5, bold=False, shadow=True)


# Stadium info panels: OBJ tiles $000-$0FF = LZ $0E:C680, $100-$1FF = LZ $0E:D015. Panel k = 7x6 16x16 sprites,
# sheet sprite 42k + j (8 sprites per sheet row). The name: pixel rows 10-22, one colour on 13, no outline.
STAD_SPR = (0x074680, 0x075015)
STAD_NAMES = [("JINGU WOODS", 11), ("MT. ROKKO", 12), ("AMERICAN", 9)]   # 神宮の森, 六甲山, アメリカン


def panel_rows(k, r0, r1, c0, c1):
    """OBJ tile numbers of panel k, tile rows r0..r1, cols c0..c1."""
    def tile(r, c):
        i = 42 * k + (r // 2) * 7 + c // 2
        return (i // 8) * 32 + (i % 8) * 2 + (r % 2) * 16 + c % 2
    return [[tile(r, c) for c in range(c0, c1 + 1)] for r in range(r0, r1 + 1)]


def stadium_names(block):
    def fn(b):
        delta = 0x100 * 32 * block
        for k, (text, ink) in enumerate(STAD_NAMES):
            rows = panel_rows(k, 1, 2, 1, 12)
            if not all(block * 0x100 <= t < (block + 1) * 0x100 for r in rows for t in r):
                continue
            erase(b, delta, rows, glyph=(ink,), bg=13)
            draw(b, delta, rows, text, fill=ink, outline=13)
    return fn


# ---- starting pitcher select + batting order: BG1 tiles LZ $1A:B200, 32x64 map = metatiles idx $1F:E938 (screen 0:
# pitcher select) / $1F:E9B8 (screen 1: batting order; vscroll picks the half), defs LZ $1F:8FA6.
# Headers rows 4-5: 先発投手を選んで下さい。 cols 5-27 = tiles $01-$2C; 打順を決めて下さい。 cols 7-26 = $66-$7A plus
# the shared を…下さい。 tiles. Glyph 1, shadow 15 on 0. Both headers' tiles form one pool, 32 per header.
PITCH_TILES, PITCH_DEFS, PITCH_IDX = 0x0D3200, 0x0F8FA6, (0x0FE938, 0x0FE9B8)
PITCH_HEADS = [(0, (5, 27), "PITCHER SELECT"), (1, (7, 26), "BATTING ORDER")]


def pitcher_select(orig):
    meta = Meta(orig, PITCH_IDX, bytearray(decompress(orig, PITCH_DEFS)[0]))
    pool = span(0x01, 0x2C) + span(0x66, 0x7A)
    rects = [(retitle(meta, s, 4, clear, (8, 23), pool[32 * k:32 * k + 32]), text)
             for k, (s, clear, text) in enumerate(PITCH_HEADS)]

    def tiles(b):
        for t in pool:
            erase(b, 0, [[t]], glyph=(1, 15), bg=0)
        for rect, text in rects:
            draw(b, 0, rect, text, fill=1, outline=15, shadow=True)

    def defs(b):
        b[:] = meta.defs
    return {PITCH_TILES: tiles, PITCH_DEFS: defs, PLATE_SPR: mode_plates,
            ALLSTAR_PLATE: lambda b: _plate(b, 0, "ALL-STAR", y0=9, x1=85)}   # kana from px row 9; frame x 86+


# ---- mode plates (top of several screens): LZ $0E:9A41, four 4-tile-row plates (tile 64p + 16r + c, 16 wide);
# glyph 3 lit 1 shaded 5 on 4, inside a slanted frame (erase only px rows 10-25, x 20-92 of cols 2-14).
PLATE_SPR = 0x071A41
MODE_PLATES = {0: "LEAGUE", 1: "HERO MODE", 3: "DRAFT"}   # 2 = OPTIONS, already English


ALLSTAR_PLATE = 0x07E711   # オールスター: one plate, same format (p = 0)


def _plate(b, p, text, y0=10, x1=92):
    area = [[64 * p + 16 * r + c for c in range(2, 15)] for r in range(4)]
    for px, py, t, x, y in gfxtext._pixels(area):
        # the slanted frame is left of x 14 from row 13 down: き's stroke at x 18-19 (HERO MODE plate) goes too
        if y0 <= py <= 25 and (20 if py < 13 else 17) <= px <= x1 and gfxtext._get(b, t * 32, x, y) in (1, 3, 5):
            gfxtext._put(b, t * 32, x, y, 4)
    rect = [[64 * p + 16 * r + c for c in range(3, 13)] for r in range(1, 4)]
    room = 80 - len(text_mask(text)[0]) - 2   # the plate's centre is 5 px right of the rect's
    draw(b, 0, rect, text, fill=1, outline=3, shadow=True, dy=1, dx=min(5, room - room // 2))


def mode_plates(b):
    for p, text in MODE_PLATES.items():
        _plate(b, p, text)


# ---- in-game panels: BG3 2bpp font LZ $14:F69B (code = tile, n*16; glyph colour 1 = plane 0), text written by
# bank $01 code into a buffer. Same engine as SF1 (tools/build_sf1.py edit_font / HOOKS), offsets differ.
GAME_FONT = 0x0A769B
ERA_R = 0xCA        # 回: free once the inning label is TOP/BOT (its only LDA #$CA). Blank tiles all fill maps.
# (file offset, original bytes, new bytes, why)
GAME_CODE = [
    # inning label "NN回オモテ/ウラ" ($01:BE3E) -> "TOP 1" / "BOT12": letters $D382-6, tens $D388 (0 = blank), ones $D38A
    (0x00BE54, "8d82d3", "8d88d3", "inning tens digit -> $D388"),
    (0x00BE5B, "8d84d3", "8d8ad3", "inning ones digit -> $D38A"),
    (0x00BE5E, "a9ca8d86d3", "a9208d8cd3", "回 -> blank at $D38C"),
    (0x00BE68, "a9988d88d3a9b68d8ad3a9a68d8cd3", "a9548d82d3a94f8d84d3a9508d86d3", "オモテ -> TOP"),
    (0x00BE79, "a9968d88d3a9ba8d8ad3a9938d8cd3", "a9428d82d3a94f8d84d3a9548d86d3", "ウラ -> BOT"),
    # pitcher panel ($01:C15A): 防 $D144, ERA digits $D146-$D14C, blank $D14E -> ERA in $D144/$D146, digits one right
    (0x00C174, "9d46d1", "9d48d1", "ERA ones -> $D148"),
    (0x00C179, "9d48d1", "9d4ad1", "ERA point -> $D14A"),
    (0x00C181, "9d4ad1", "9d4cd1", "ERA tenths -> $D14C"),
    (0x00C186, "9d4cd1", "9d4ed1", "ERA hundredths -> $D14E"),
    (0x00C189, "a9209d4ed1", f"a9{ERA_R:02x}9d46d1", "blank at $D14E -> ERA right half at $D146"),
    # relief list ERA ($01:D067): 防 $D946, digits from $D94A; $D948 never written -> JSR to a stub writing both halves
    (0x00D067, "a9cb9946d9", "20c4fdeaea", "relief ERA: LDA #防 / STA $D946,y -> JSR $FDC4"),
    (0x00FDC4, "ff" * 16, f"a9cb9946d9a9{ERA_R:02x}9948d9a9209949d960",
     "$01:FDC4 (free): ERA left/right -> $D946/$D948, attr $20 -> $D949 (else behind BG1), RTS"),
    # substitution menu ($01:CF80): items after CANCEL add tile bit 8 (tall kana set at $122+) -> ASCII font for all
    (0x00CFAF, "f002", "8002", "menu item attr: BEQ over INC $3A -> BRA"),
]


def game_font(b):
    from namefont import render

    def text_tiles(first, s, x0=0):
        img = render(s, x0)
        for k, t in enumerate(first):
            b[t * 16:t * 16 + 16] = img[k * 16:k * 16 + 16]
    text_tiles([0xCC], "HR")                 # 本 (home runs)
    text_tiles([0x19, 0x1A], "RBI", 1)       # 打点
    text_tiles([0xCB, ERA_R], "ERA", 1)      # 防
    for t, ch in ((0x5D, "L"), (0x5E, "R"), (0x5F, "S")):   # 左 右 両: throws/bats
        b[t * 16:t * 16 + 16] = b[ord(ch) * 16:ord(ch) * 16 + 16]
    import paper
    paper.stadium_tiles(b)


# Pitcher list hand marks: 2bpp sheet LZ $1C:8000 (BG3, tile n at n*16): 左 = $B2/$B3, 右 = $B4/$B5 (top/bottom).
# The bench list (substitutions) shows them from LZ $1F:9F90 at BG3 tile $100: 左 $00/$01, 右 $02/$03, 両 $04/$05.
LIST_SHEET, BENCH_SHEET = 0x0E0000, 0x0F9F90


def hand_marks(first):
    def fn(b):
        import text
        for k, ch in enumerate("LRS"):
            t = first + 2 * k
            rows = [r | r >> 1 for r in text.glyph(ch)]   # bold, like the kanji strokes
            b[t * 16:t * 16 + 32] = bytes(v for r in rows for v in (r, 0))
    return fn


# Scoreboard stat header: sprite sheet LZ $0F:E3F5 (4bpp, 16-wide), the box = 32x32 sprites at tiles SB_SPR (left to
# right). Labels 打 安 打率 本 振 盗 併 失 on px rows 8-15, colour 1 on 6; (x0, x1) = each kanji's extent.
SB_SHEET = 0x07E3F5
SB_SPR = [0x00, 0x04, 0x08, 0x0C, 0x40, 0x44, 0x48, 0x4C]
SB_LABELS = [((72, 80), "AB"), ((89, 96), "H"), ((112, 127), "AVG"), ((136, 142), "HR"), ((152, 160), "SO"),
             ((168, 176), "SB"), ((184, 192), "DP"), ((200, 208), "E")]


def scoreboard(b):
    import gfxtext
    from namefont import render, width

    def at(x, y):
        return (SB_SPR[x // 32] + (x % 32) // 8 + (y // 8) * 16) * 32, x % 8, y % 8
    for y in range(8, 16):
        for x in range(66, 214):
            gfxtext._put(b, *at(x, y), 6)
    for (x0, x1), s in SB_LABELS:
        img, left = render(s), (x0 + x1 + 1 - width(s)) // 2
        for y in range(8):
            for x in range(width(s)):
                if img[(x // 8) * 16 + y * 2] >> (7 - x % 8) & 1:
                    gfxtext._put(b, *at(left + x, 8 + y), 1)


# Umpire banners (tools/umpire.py): BG3 block LZ $19:F629 at BG3 tile $100, tables $01:BC1B (1-5) / $01:C3D5 (1-3).
# Slots = the tiles the Japanese banners use, minus the outfield grass tiles バッターアウト borrows.
BANNER_TILES = 0x0CF629
BANNERS = ((0x00BC1B, 1, "BALL"), (0x00BC1B, 2, "STRIKE"), (0x00BC1B, 3, "STRIKEOUT"), (0x00BC1B, 4, "BALL FOUR"),
           (0x00BC1B, 5, "HIT BY PITCH"), (0x00C3D5, 1, "OUT"), (0x00C3D5, 2, "SAFE"), (0x00C3D5, 3, "FOUL"))
GRASS = {0x8B, 0x8C, 0x94, 0x95}


def banner_slots(orig):
    used = {(orig[off + 72 * k + 2 * i] | orig[off + 72 * k + 2 * i + 1] << 8) & 0x3FF
            for off, k, _ in BANNERS for i in range(36)}
    return sorted(t - 0x100 for t in used if 0x100 <= t < 0x200 and t - 0x100 not in GRASS)


# Substitution menus: 6 rows x 8 cells of menu-font codes (letters = ASCII; $22-$3F hold the tall kana/kanji).
SUB_MENUS = [(0x00CFE4, ("", "CANCEL", "RELIEF", "PITCHER", "CHANGE", "FIELDER")),   # リリーフ / 野手交代
             (0x00D014, ("", "CANCEL", "PINCH", "HITTER", "PINCH", "RUNNER"))]       # 代打 / 代走


# Substitution panel headers 守備交代 / 代打 / リリーフ / 代走 (tools/bench.py): BG1 block LZ $1C:A6DA, 30 raw 4x4
# metatiles at $1E:E923 (file 0xF6923), 3 per header.
BENCH_TILES, BENCH_META, BENCH_N = 0x0E26DA, 0x0F6923, 30
BENCH_HEADS = [(10, ["FIELDER", "CHANGE"]), (18, ["PINCH", "HITTER"]), (24, ["RELIEF"]), (27, ["PINCH", "RUNNER"])]


def game_panels(orig):
    import bench
    import calls
    import umpire
    slots = banner_slots(orig)
    raw = dict(umpire.tables(orig, BANNERS, slots))
    raw.update(bench.meta_edits(orig, BENCH_META, BENCH_HEADS, BENCH_N))
    for off, rows in SUB_MENUS:
        assert orig[off + 8:off + 16] == b"CANCEL  "
        raw[off] = b"".join(r.ljust(8).encode("ascii") for r in rows)
    for off, old, new, why in GAME_CODE:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        assert orig[off:off + len(old)] == old, f"{off:#x} ({why}): original bytes differ"
        raw[off] = new
    def list_sheet(b):
        hand_marks(0xB2)(b)
        b[VOTE_MARK * 16:VOTE_MARK * 16 + 16] = bytes(16)   # 票 after the all-star vote counts: blank
        from namefont import render
        rank = render("Rank")                               # 評価 (draft list rating) -> $F8/$F9, as SF1
        b[0xF8 * 16:0xF9 * 16] = bytes(v for r in rank[0:16:2] for v in (r, 0))
        b[0xF9 * 16:0xFA * 16] = bytes(v for r in rank[16:32:2] for v in (r, 0))

    return {GAME_FONT: game_font, LIST_SHEET: list_sheet, BENCH_SHEET: hand_marks(0x00), SB_SHEET: scoreboard,
            SB_M7: (scoreboard_innings, (0x0065CA,)),   # loaded through the 24-bit pointer at $00:E5CA
            BANNER_TILES: umpire.tile_edit(BANNERS, slots),
            BENCH_TILES: bench.tile_edit(orig, BENCH_META, BENCH_HEADS, BENCH_N, fill=6, shadow=4),
            CALLS: calls.edit([120, 88, 104])}, raw


CALLS = 0x0760E1   # プレイボール / チェンジ / ゲームセット strips (tools/calls.py, same format as SF1)


# ---- hero type cards: captions めざせ!エース! / めざせ!4番!! under the two cards (BG1, map rows 22-23, cols 6-13 and
# 18-25; metatile defs LZ TYPE_DEFS, index TYPE_IDX). Glyph tiles = LZ TYPE_TILES tiles 2-18 (17); the English is
# one 8 px row per caption (name font, colour 7, shadow 8), 8 tiles each, the row below blank (tile 0).
TYPE_TILES, TYPE_DEFS, TYPE_IDX = 0x0FB9DB, 0x0BFF91, 0x0AFF7B
TYPE_CAPS = [(6, "BE THE ACE!"), (18, "BAT CLEANUP!")]


def type_cards(orig):
    from namefont import GLYPHS
    meta = Meta(orig, (TYPE_IDX,), bytearray(decompress(orig, TYPE_DEFS)[0]))
    imgs, raw = [], {}
    for k, (c0, text) in enumerate(TYPE_CAPS):
        ink, x = set(), 0
        for ch in text:
            g = GLYPHS[ch]
            ink |= {(x + dx, 1 + y) for y, row in enumerate(g[:6]) for dx, p in enumerate(row) if p == "#"}
            x += len(g[0]) + 1
        assert x - 1 <= 63, text
        x0 = (64 - (x - 1)) // 2
        img = {(px + x0 + 1, py + 1): 8 for px, py in ink}
        img.update({(px + x0, py): 7 for px, py in ink})
        imgs.append(img)
        for c in range(8):
            for r in (22, 23):
                o, w = meta.own(0, r, c0 + c)
                raw[o] = w
            meta.set(0, 22, c0 + c, 2 + 8 * k + c)
            meta.set(0, 23, c0 + c, 0)

    def tiles(b):
        for k, img in enumerate(imgs):
            for c in range(8):
                t = 2 + 8 * k + c
                for y in range(8):
                    for x in range(8):
                        gfxtext._put(b, t * 32, x, y, img.get((c * 8 + x, y), 0))

    def defs(b):
        b[:] = meta.defs
    return {TYPE_TILES: tiles, TYPE_DEFS: defs}, raw


# ---- hero profile labels: BG1 tiles of the name-entry block (namegrid.TILES, tile n at n*32; build_sf2 chains this
# after namegrid's edit). White 7, shadow 8 on 4. The values are font text (text.PROF_VALUES).
def _row(t, n):
    return list(range(t, t + n))


PROFILE_LABELS = [
    ([_row(0xF4, 2), _row(0xFF, 2)], "/"),          # 月 (MM/DD)
    ([_row(0xF6, 2), _row(0x101, 2)], ""),          # 日
    ([_row(0xF9, 6), _row(0x103, 6)], "Born"),      # 誕生日
    ([_row(0x109, 6), _row(0x10F, 6)], "Throws"),   # 利き腕
    ([_row(0x115, 6), _row(0x11B, 6)], "Bats"),     # 打席
    ([_row(0x121, 6), _row(0x127, 6)], "Color"),    # 好きな色
    ([_row(0x12E, 2), _row(0x130, 2)], "Q"),        # 問 before the question number (quiz screen)
]


def profile_labels(b):
    for rows, text in PROFILE_LABELS:
        erase(b, 0, rows, glyph=(7, 8), bg=4)
        if text:
            draw(b, 0, rows, text, fill=7, outline=8, shadow=True, bold=False,
                 align="right" if text == "Q" else "center")


# ---- hero stats sheet ("Is this hero OK?"): BG1 tiles LZ SHEET_TILES (231, tile n at n*32; the game DMAs 512
# tiles from the buffer, so new tiles go from 231 on), metatile defs LZ SHEET_DEFS, one index list per hero type.
# Labels share tiles (ス, まがり, 打, い), so every label cell gets a private metatile (Meta.own) and fresh tiles.
SHEET_TILES, SHEET_DEFS = 0x0B5497, 0x0F743D
SHEET_IDX = (0x0F89AE, 0x0F8A2E)   # pitcher, batter
SHEET_LABELS = [   # (screens, row (2 tall), first col, last col, text)
    ((0,), 7, 3, 8, "ERA"), ((0,), 9, 3, 8, "Speed"), ((0,), 11, 3, 8, "Stamina"),
    ((0,), 7, 16, 21, "R curve"), ((0,), 9, 16, 21, "L curve"), ((0,), 11, 16, 21, "Fork"),   # 右/左まがり, フォーク
    ((1,), 7, 3, 8, "AVG"), ((1,), 9, 3, 8, "HR"), ((1,), 11, 3, 8, "RBI"),
    ((1,), 7, 16, 21, "Speed"), ((1,), 9, 16, 21, "Arm"), ((1,), 11, 16, 21, "Fielding"),    # 足/肩/守備
    ((0, 1), 13, 3, 8, "Throws"), ((0, 1), 15, 3, 8, "Bats"), ((0, 1), 17, 3, 8, "Color"),
    ((0, 1), 13, 16, 21, "Fame"),                                                          # 人気
    ((0, 1), 17, 18, 19, "/"), ((0, 1), 17, 22, 28, "Birthday"),                           # 月, 日 + 生まれ
    ((0, 1), 24, 18, 21, "Yes"), ((0, 1), 24, 23, 25, "No"),                               # はい いいえ
]


def hero_sheet(orig):
    meta = Meta(orig, SHEET_IDX, bytearray(decompress(orig, SHEET_DEFS)[0]))
    raw, rects, nxt = {}, [], 231
    for screens, r, c0, c1, text in SHEET_LABELS:
        n = c1 - c0 + 1
        rows = [list(range(nxt, nxt + n)), list(range(nxt + n, nxt + 2 * n))]
        nxt += 2 * n
        rects.append((rows, text))
        for s in screens:
            for h in (0, 1):
                for i in range(n):
                    o, w = meta.own(s, r + h, c0 + i)
                    raw[o] = w
                    d = meta._at(s, r + h, c0 + i, editing=True)
                    old = meta.defs[d] | meta.defs[d + 1] << 8
                    meta.defs[d:d + 2] = ((old & 0x3C00) | rows[h][i]).to_bytes(2, "little")   # no flips
    assert nxt <= 512, nxt

    def tiles(b):
        assert len(b) == 231 * 32
        b += bytes(b[0x0B * 32:0x0C * 32]) * (nxt - 231)   # tile $0B = plain panel (colour 4)
        for rows, text in rects:
            draw(b, 0, rows, text, fill=7, outline=8, shadow=True, bold=False, gap=0,
                 align="center" if text in ("/", "Yes", "No") else "left",
                 dx=3 if text == "Birthday" else 0)   # clear of the day digits

    def defs(b):
        b[:] = meta.defs
    return {SHEET_TILES: tiles, SHEET_DEFS: defs, ROLE_BLOCK: roles, WELCOME_TILES: welcome}, raw


# ---- hero replace list: BG3 2bpp block ROLE_BLOCK (tile n at n*16; the profile values' block too). 16x16 position
# glyphs (tiles t, t+1 over t+2, t+3) 控 投 捕 一 二 三 遊 左 中 右 at $60 + 4k ($88 = DH, already Latin); 32x16
# roles 先発 / リリーフ (tiles t..t+3 over t+4..t+7) at $8C / $94. Ink 1 on 0.
ROLE_BLOCK = 0x0770DD
ROLE_GLYPHS = [(0x60 + 4 * k, 2, s) for k, s in enumerate(["BN", "P", "C", "1B", "2B", "3B", "SS", "LF", "CF", "RF"])]
ROLE_GLYPHS += [(0x8C, 4, "SP"), (0x94, 4, "RP")]


def roles(b):
    for t0, w, text in ROLE_GLYPHS:
        from text import glyph   # Spleen 8x16, as the hero font (text_mask's R reads as A at this size)
        m = ["".join(f"{glyph(c)[y]:08b}" for c in text).replace("0", ".").replace("1", "#") for y in range(16)]
        mw, mh = len(m[0]), len(m)
        assert mw <= w * 8, text
        x0, y0 = (w * 8 - mw) // 2, 0
        for y in range(16):
            for x in range(w * 8):
                on = 0 <= y - y0 < mh and 0 <= x - x0 < mw and m[y - y0][x - x0] == "#"
                o = (t0 + (y // 8) * w + x // 8) * 16 + (y % 8) * 2
                bit = 0x80 >> (x % 8)
                b[o] = b[o] | bit if on else b[o] & ~bit
                b[o + 1] &= ~bit


# ---- hero signing picture: banner 入団おめでとう = BG1 tiles $0A-$17 over $19-$26 of LZ WELCOME_TILES (tile n at
# n*32), ink 4 on 7.
WELCOME_TILES = 0x0C372E


def welcome(b):
    rows = [list(range(0x0A, 0x18)), list(range(0x19, 0x27))]
    erase(b, 0, rows, glyph=(4,), bg=7)
    draw(b, 0, rows, "Welcome aboard!", fill=4, outline=7, bold=False)


# ---- title logo: BG1 4bpp tiles LZ LOGO_TILES (256), metatile defs LZ LOGO_DEFS (31: 0 blank, 1-30), one index
# list LOGO_INDEX (positions 2-31 -> 1-30; rows 0-15 of the map, +$2000 at expansion). games/sf2/logo.bin from
# tools/make_logo_sf2.py; position k -> metatile k+1 (defs extended to 33). The ball keeps its tiles; (R) is drawn in logo.bin.
LOGO_TILES, LOGO_DEFS, LOGO_INDEX = 0x0B96AF, 0x0F97E3, 0x0FED9B
LOGO_BALL = [(2, 12), (2, 13), (2, 14), (3, 12), (3, 13), (3, 14)]
BALL_C, BALL_R2 = (109, 22), 12 ** 2   # ball centre (logo px) and radius^2: pixels outside are old strokes


def title_logo(orig):
    import struct
    from pathlib import Path
    import logo
    px, pal, _ = logo.load(Path(__file__).parent / "logo.bin")
    defs = struct.unpack("<496H", decompress(orig, LOGO_DEFS)[0])
    index = struct.unpack("<64H", orig[LOGO_INDEX:LOGO_INDEX + 128])
    assert not any(w & 0x3FF for w in defs[:16])   # metatile 0 = blank (tile 0)

    def word(r, c):
        return defs[index[(r // 4) * 8 + c // 4] * 16 + (r % 4) * 4 + c % 4]

    keep = {cell: word(*cell) for cell in LOGO_BALL}   # (R) is part of logo.bin
    kept = {w & 0x3FF for w in keep.values()}
    tiles, index_of, words = logo.tile(px, pal, keep, [t for t in range(1, 256) if t not in kept])

    def tile_edit(b):
        for data, t in index_of.items():
            b[t * 32:t * 32 + 32] = data
        for r, c in LOGO_BALL:   # the ball's cells also hold bits of スーパー: keep the disc only
            w = keep[r, c]
            t, hf, vf = w & 0x3FF, w >> 14 & 1, w >> 15 & 1
            for y in range(8):
                for x in range(8):
                    X, Y = c * 8 + (7 - x if hf else x), r * 8 + (7 - y if vf else y)
                    if (X - BALL_C[0]) ** 2 + (Y - BALL_C[1]) ** 2 > BALL_R2:
                        gfxtext._put(b, t * 32, x, y, 0)

    def defs_edit(b):
        assert len(b) == 31 * 32
        b.extend(bytes(2 * 32))
        for pos in range(32):
            for i in range(16):
                w = words[(pos // 8) * 4 + i // 4, (pos % 8) * 4 + i % 4]
                b[(pos + 1) * 32 + i * 2:(pos + 1) * 32 + i * 2 + 2] = w.to_bytes(2, "little")
    return {LOGO_TILES: tile_edit, LOGO_DEFS: defs_edit}, \
        {LOGO_INDEX: b"".join((pos + 1).to_bytes(2, "little") for pos in range(32))}


def edits(orig):
    """-> ({LZ source: block edit}, {file offset: raw bytes})"""
    lz, raw = {}, {}
    import paper
    for screen in (title_logo, type_cards, hero_sheet, allstar_header, vote_screen, draft_header, lottery_header, signed_header, rokkosan, menu, options, team_select, stadium, pitcher_select, game_panels, paper.edits):
        out = screen(orig)
        lz_edits, raw_edits = out if isinstance(out, tuple) else (out, {})
        for src, fn in lz_edits.items():
            assert src not in lz, hex(src)
            lz[src] = fn
        raw.update(raw_edits)
    return lz, raw
