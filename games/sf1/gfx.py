"""SF1 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf1.py.

Each entry of EDITS is (source file offset of the LZ block, function(block bytearray)). The build decompresses
the block, runs the function, recompresses it to expanded ROM and repoints every loader (tools/lzcat.py).
Tile rectangles were captured from VRAM dumps with `python3 tools/gfxtext.py rect ...`.
"""
import gfxtext
from gfxtext import draw, erase

MENU_TILES, MENU_MAP = 0x0C19F0, 0x0D0000   # main menu + mode select: BG1 tiles (tile n at n*32), BG1 maps


def _span(a, b):
    return list(range(a, b + 1))


def _cells(entries):
    return [[e] for e in entries]


# ---- main menu / mode select headers (BG1, palette 7: text 1, shadow 7, on 0)
MODE_WORD = [[0x1C01, 0x1C02, 0x1C05, 0x1C06], [0x1C15, 0x1C16, 0x1C19, 0x1C1A]]   # モ ド (after the map swap)
MENU_WORD = [[0x1DA6, 0x1DA7, 0x1DA8, 0x1DA9], [0x1DAA, 0x1DAB, 0x1DAC, 0x1DAD]]   # メ ニ (after the map move)
TAIL = [[0x1C00 | t for t in _span(0x07, 0x14)], [0x1C00 | t for t in _span(0x1B, 0x28)]]  # を選んで下さい (shared)
HEADER_ALL = _span(0x1C01, 0x1C28) + _span(0x1DA6, 0x1DAF)

# ---- main menu panel labels (BG1, palette 7: cream 1, shadow 3/4, highlight 5/6, bar 2)
LABEL_GLYPH = (1, 3, 4, 5, 6)
LEAGUE = [_span(0x1E43, 0x1E49), _span(0x1E54, 0x1E5A)]                 # 公式戦: cols 5-11, rows 13-14
EXHIB = [_span(0x1E4B, 0x1E53), _span(0x1E5D, 0x1E65)]                  # 紅白戦: cols 18-26 (remapped)
ALLSTAR = [_span(0x1F02, 0x1F09), _span(0x1F15, 0x1F1C)]                # オールスター: cols 5-12, rows 24-25
DRAFT = [_span(0x1F0C, 0x1F11), _span(0x1F1F, 0x1F24)]                  # ドラフト: cols 20-25 (remapped)
LABEL_TILES = (_span(0x1E43, 0x1E4D) + _span(0x1E4E, 0x1E53) + _span(0x1E54, 0x1E65)
               + _span(0x1F00, 0x1F12) + _span(0x1F13, 0x1F24))
LABEL_ROW15 = [0x1E66, 0x1E67, 0x1E68, 0x1E69, 0x1E6A, 0x1E6B, 0x1E6C, 0x1E6D,     # bar bottom under 公式戦/紅白戦:
               0x1E6E, 0x1E6F, 0x1E70, 0x1E71, 0x1E72, 0x1E73, 0x1E74]              # glyph shadow in pixel row 0


def menu_tiles(b):
    for t in HEADER_ALL:
        erase(b, 0, [[t]], glyph=(1, 7), bg=0)
    draw(b, 0, MODE_WORD, "MODE", fill=1, outline=7, bold=False, shadow=True)
    draw(b, 0, MENU_WORD, "MENU", fill=1, outline=7, bold=False, shadow=True)
    draw(b, 0, TAIL, "SELECT", fill=1, outline=7, bold=False, shadow=True, align="left", dx=4)
    for t in LABEL_TILES:
        erase(b, 0, [[t]], glyph=LABEL_GLYPH, bg=2)
    for t in LABEL_ROW15:
        erase(b, 0, [[t]], glyph=LABEL_GLYPH, bg=2, ymax=1)
    for rows, text in ((LEAGUE, "League"), (EXHIB, "Exhibition"), (ALLSTAR, "All-Star"), (DRAFT, "Draft")):
        draw(b, 0, rows, text, fill=1, outline=4, bold=False)  # bold "Exhibition" is 79 px > 72
    _small_text(b, SIGN, "SIGNED", ink=1, paper=5, x0=0, w=48, top=4, ymin=1, ymax=13)


# 入団決定 sign in the Draft picture: map cols 20-25, rows 17-18 (white 5, ink 1)
SIGN = [_span(0x0E7B, 0x0E80), _span(0x0E8D, 0x0E92)]


def _small_text(b, rows, text, ink, paper, x0, w, top, ymin, ymax):
    """Erase ink in rect rows ymin..ymax-1 (to paper), then the name font's capitals centred in x0..x0+w."""
    import namefont
    pix = list(gfxtext._pixels(rows))
    for px, py, t, x, y in pix:
        if ymin <= py < ymax and gfxtext._get(b, t * 32, x, y) == ink:
            gfxtext._put(b, t * 32, x, y, paper)
    where = {(px, py): (t * 32, x, y) for px, py, t, x, y in pix}
    width = sum(len(namefont.GLYPHS[c][0]) for c in text) + len(text) - 1
    x = x0 + (w - width) // 2
    for c in text:
        g = namefont.GLYPHS[c]
        for yy, row in enumerate(g[:6]):
            for dx, p in enumerate(row):
                if p == "#":
                    gfxtext._put(b, *where[x + dx, top + yy], ink)
        x += len(g[0]) + 1


def _menu_cell(row, col):
    """Byte offset of a main-menu map cell in MENU_MAP (4x4-cell chunks; header rows sit one chunk further)."""
    return 0x6A0 + row // 4 * 0x100 + col // 4 * 0x20 + row % 4 * 8 + col % 4 * 2 + (0x20 if row < 4 else 0)


def _mode_cell(row, col):
    return row // 4 * 0x100 + col // 4 * 0x20 + row % 4 * 8 + col % 4 * 2


def _set(b, off, entry):
    b[off:off + 2] = entry.to_bytes(2, "little")


def _get(b, off):
    return int.from_bytes(b[off:off + 2], "little")


def menu_map(b):
    def put(cell, row, col0, entries):
        for i, e in enumerate(entries):
            _set(b, cell(row, col0 + i), e)

    # headers, rows 2-3: "MODE"/"MENU" (4 own tiles) at cols 10-13, the shared tail "SELECT" at cols 14-27
    # (menu map cols >= 28 of rows 0-3 fall outside the fitted layout: stay left of them)
    assert _get(b, _mode_cell(2, 6)) == 0x1C01 and _get(b, _mode_cell(3, 11)) == 0x1C1A
    assert _get(b, _menu_cell(2, 5)) == 0x1DA6 and _get(b, _menu_cell(3, 13)) == 0x1C1B
    for cell, col0, word in ((_mode_cell, 6, MODE_WORD), (_menu_cell, 5, MENU_WORD)):
        for r in (0, 1):
            put(cell, 2 + r, col0, [0] * (10 - col0) + word[r] + TAIL[r])
    # 紅白戦 / ドラフト bars: plain bar (1CC6) across cols 17-28, then the label's own tiles, all unique
    for row, col0, tiles in ((13, 18, EXHIB[0]), (14, 18, EXHIB[1]), (24, 20, DRAFT[0]), (25, 20, DRAFT[1])):
        assert _get(b, _menu_cell(row, 17)) == 0x1CC6, row
        put(_menu_cell, row, 17, [0x1CC6] * 12)
        put(_menu_cell, row, col0, tiles)


TEAM_TILES = 0x0D54C3   # team select: BG1 mode 3, 8bpp (tile n at n*64)
TEAM_HEADER = [list(range(0x01, 0x15)), list(range(0x18, 0x2C))]   # チームを選んで下さい: cols 6-25, rows 4-5


def team_tiles(b):
    gfxtext.BPP = 8
    try:
        erase(b, 0, TEAM_HEADER, glyph=(45, 43, 40, 24), bg=0)
        draw(b, 0, TEAM_HEADER, "TEAM SELECT", fill=45, outline=43, bold=False, shadow=True)
    finally:
        gfxtext.BPP = 4


# ---- mode title ovals (sprites, 16 tiles per VRAM row; each oval 16x4 tiles, text in tile rows 1-2, x 32-95):
# interior colour 4, text c with highlight 9/b and shadow 6/7
OVALS, ALLSTAR_OVAL = 0x0AA285, 0x0AB12F   # 公式戦 紅白戦 OPTIONS ドラフト / オールスター


def _oval(b, top, text):
    """Each oval has its own text colour: keep the most used one that is not a highlight/shadow."""
    inner = [[(top + r) * 16 + c for c in range(3, 13)] for r in (1, 2, 3)]
    counts = {}
    for px, py, t, x, y in gfxtext._pixels(inner):
        v = gfxtext._get(b, t * 32, x, y)
        if py < 18 and v not in (4, 6, 7, 9, 11):
            counts[v] = counts.get(v, 0) + 1
    fill = max(counts, key=counts.get)
    erase(b, 0, inner, glyph=[v for v in range(16) if v != 4], bg=4, ymax=18)  # shadows reach y 25, rim from 26
    wide = [[(top + r) * 16 + c for c in range(3, 13)] for r in (1, 2)]
    draw(b, 0, wide, text, fill=fill, outline=0x7, bold=False)


def ovals(b):
    for top, text in ((0, "League"), (4, "Exhibition"), (12, "Draft")):
        _oval(b, top, text)


def allstar_oval(b):
    _oval(b, 0, "All-Star")


# ---- lineup headers (BG1 palette 6: text 1, shadow 2, on 0). One map block holds both screens; the two headers
# share tiles (を, で, 下さい). Each gets its own tiles, topped up from the shared ones, in a centred run.
LINEUP_TILES, LINEUP_MAP = 0x0D8000, 0x0DC291
PITCH_HDR = [[0x1800 | t for t in range(0x01, 0x17)], [0x1800 | t for t in range(0x17, 0x2D)]]   # cols 5-26
BAT_HDR = [[0x185C, 0x185D, 0x185E, 0x185F, 0x1809, 0x180A, 0x1860, 0x1861, 0x1862, 0x1863, 0x180F, 0x1864,
            0x1811, 0x1812, 0x1813, 0x1814, 0x1815, 0x1816],                                          # cols 7-24
           [0x1865, 0x1866, 0x1867, 0x1868, 0x181F, 0x1820, 0x1869, 0x186A, 0x186B, 0x186C, 0x1825, 0x1826,
            0x1827, 0x1828, 0x1829, 0x182A, 0x182B, 0x182C]]
PITCH_TEXT, PITCH_COLS = "PITCHER SELECT", 14
BAT_TEXT, BAT_COLS = "BATTING ORDER", 13


def _lineup_split():
    """-> (pitcher rows, batting rows) of distinct tiles."""
    prow, brow = [], []
    for p, bt in zip(PITCH_HDR, BAT_HDR):
        shared = [t for t in p if t in bt]
        p_own = [t for t in p if t not in bt]
        b_own = [t for t in bt if t not in p]
        need = PITCH_COLS - len(p_own)
        prow.append(p_own + shared[:need])
        brow.append(b_own + shared[need:need + BAT_COLS - len(b_own)])
        assert len(prow[-1]) == PITCH_COLS and len(brow[-1]) == BAT_COLS
    return prow, brow


def lineup_tiles(b):
    for t in {e for r in PITCH_HDR + BAT_HDR for e in r}:
        erase(b, 0, [[t]], glyph=(1, 2), bg=0)
    prow, brow = _lineup_split()
    draw(b, 0, prow, PITCH_TEXT, fill=1, outline=2, bold=False, shadow=True)
    draw(b, 0, brow, BAT_TEXT, fill=1, outline=2, bold=False, shadow=True)


def _lineup_cell(base, row, col):
    return base + col // 4 * 0x20 + row % 4 * 8 + col % 4 * 2   # rows 4-7 of either map


def lineup_map(b):
    prow, brow = _lineup_split()
    for base, rows, first, last, ncols, orig in ((0x20, prow, 5, 26, PITCH_COLS, PITCH_HDR),
                                                 (0x480, brow, 7, 24, BAT_COLS, BAT_HDR)):
        assert _get(b, _lineup_cell(base, 4, first)) == orig[0][0]
        assert _get(b, _lineup_cell(base, 5, last)) == orig[1][-1]
        col0 = (32 - ncols) // 2
        for r in (0, 1):
            for c in range(first, last + 1):
                _set(b, _lineup_cell(base, 4 + r, c), 0x0C00)
            for i, e in enumerate(rows[r]):
                _set(b, _lineup_cell(base, 4 + r, col0 + i), e)


# ---- draft sprite captions: 16x16 glyph cells, 8 per row (16 tiles per VRAM row); the game shows a phrase as a
# run of cells (OAM: 指名選手を選んで下さい = row 1 + row 2 cells 0-2). Text c, shadow d, on 0.
DRAFT_SPR = 0x098000
DRAFT_PHRASES = [
    ([(x, 0) for x in range(8)], "Draft Results"),                                  # ドラフト結果発表
    ([(x, 1) for x in range(8)] + [(x, 2) for x in range(3)], "Choose your pick"),  # 指名選手を選んで下さい
    ([(x, 2) for x in range(3, 8)] + [(x, 3) for x in range(7)], "Choose another player"),  # はずれ選手を..
    ([(x, 4) for x in range(4)], "Round"),                                         # ドラフト
    ([(4, 4)], "1"), ([(7, 3)], "2"),                                              # １ / ２ (位)
    ([(5, 4), (6, 4), (7, 4), (0, 5), (1, 5), (2, 5)], "Picks"),                   # 位選手リスト
]


def _cell_rows(cells):
    return [[(2 * cy + r) * 16 + 2 * cx + k for cx, cy in cells for k in (0, 1)] for r in (0, 1)]


def draft_sprites(b):
    for cells, text in DRAFT_PHRASES:
        rows = _cell_rows(cells)
        erase(b, 0, rows, glyph=(12, 13), bg=0)
        draw(b, 0, rows, text, fill=12, outline=13, bold=False, shadow=True)


# ---- draft round banner 第N巡を開始します (BG1 mode 3, 8bpp; text 95, shadow 92, on 0). The digit is a sprite at
# cols 9-10, so: "Round" right-aligned in cols 4-8, "begins" in cols 11-16. The map is built from 4x4 metatiles
# (block HALL_META, 16 words each; banner = metatiles 2-7 = cols 4-27, rows 4-7).
HALL_TILES, HALL_META = 0x0E0000, 0x0D86A1
HALL_L = [[0x01, 0x02, 0x03, 0x04, 0x05], [0x0F, 0x10, 0x11, 0x12, 0x13]]
HALL_R = [[0x06, 0x07, 0x08, 0x09, 0x0A, 0x0B], [0x14, 0x15, 0x16, 0x17, 0x18, 0x19]]
HALL_ALL = list(range(0x01, 0x1F))


# lottery header 封筒を選んで下さい (same tile block, BG1 rows 6-7) over the FAMISTA pattern: nearest-pixel erase
LOT_ROW6 = list(range(0x10D, 0x123))                              # cols 3-24
LOT_ROW7 = list(range(0x123, 0x127)) + list(range(0x127, 0x139))  # cols 2-5, 7-24 (col 6 is a shared bg tile)
LOT_DRAW = [list(range(0x111, 0x123)), list(range(0x127, 0x139))]  # cols 7-24


def hall_tiles(b):
    gfxtext.BPP = 8
    try:
        for t in HALL_ALL:
            erase(b, 0, [[t]], glyph=(95, 92), bg=0)
        draw(b, 0, HALL_L, "Round", fill=95, outline=92, bold=False, shadow=True, align="right")
        draw(b, 0, HALL_R, "begins", fill=95, outline=92, bold=False, shadow=True, align="left", dx=2)
        for rows in (LOT_DRAW, [LOT_ROW6[:4]], [LOT_ROW7[:4]]):  # rows 6/7 left parts are a column apart
            erase(b, 0, rows, glyph=(95, 92), bg=None)
        draw(b, 0, LOT_DRAW, "Choose an envelope", fill=95, outline=92, bold=False, shadow=True)
    finally:
        gfxtext.BPP = 4


def hall_meta(b):
    def cell(row, col):
        return ((2 + (col - 4) // 4) * 16 + (row - 4) * 4 + col % 4) * 2

    assert _get(b, cell(5, 7)) == 0x01 and _get(b, cell(6, 24)) == 0x1E
    for r, row in ((0, 5), (1, 6)):
        for col in range(4, 28):
            _set(b, cell(row, col), 0)
        for i, t in enumerate(HALL_L[r]):
            _set(b, cell(row, 4 + i), t)
        for i, t in enumerate(HALL_R[r]):
            _set(b, cell(row, 11 + i), t)


# ---- in-game umpire banners (BG3 2bpp, block BANNER_TILES at BG3 tile $100; tables of 3x12 map words per banner,
# $04:D24E (index 1-5) and $04:D9E6 (0-2)). Redrawn from scratch: free tiles $00-$AF, colour 1 fill, 2 the lower
# edge of each stroke, 3 outline; letters are Spleen bold stretched to 20 px tall. Entries keep their palette.
BANNER_TILES = 0x0EF202
BANNER_FREE = 0xB0
BANNERS = [(0x2524E, 1, "BALL"), (0x2524E, 2, "STRIKE"), (0x2524E, 3, "STRIKEOUT"), (0x2524E, 4, "BALL FOUR"),
           (0x2524E, 5, "HIT BY PITCH"), (0x259E6, 0, "OUT"), (0x259E6, 1, "SAFE"), (0x259E6, 2, "FOUL")]


def _banner_img(text, xs, bold=True, gap=2):
    m = gfxtext.text_mask(text, bold=bold, gap=gap)  # 2 px: outlines of neighbouring letters stay apart
    h, w = 20, int(len(m[0]) * xs)
    ink = {(x + 1, y + 2) for y in range(h) for x in range(w) if m[y * len(m) // h][int(x / xs)] == "#"}
    img = {}
    for x, y in ink:
        for a in (-1, 0, 1):
            for c in (-1, 0, 1):
                img[x + a, y + c] = 3
    for x, y in ink:
        img[x, y] = 1 if (x, y + 1) in ink and (x, y + 2) in ink else 2
    return img, w + 2


BANNER_SLOTS = list(range(0x00, 0xB0)) + list(range(0xDC, 0x100))  # $B0-$DB: score digits


def _banner_cols(text, xs):
    """(image, cols) at the widest stretch <= xs that fits 12 columns (thin letters as a last resort)."""
    for bold, gap in ((True, 2), (True, 1), (False, 2), (False, 1)):
        s = xs
        while s >= 1.0:
            img, w = _banner_img(text, s, bold, gap)
            if w <= 96:
                return img, (w + 7) // 8
            s -= 0.05
    raise AssertionError(f"banner {text!r} wider than 12 tiles")


def _banner_layout():
    """(tiles: [16 bytes], [(table offset, index, 36 slot indices or None)]): the widest common stretch whose
    distinct non-blank tiles fit BANNER_SLOTS."""
    for xs in (1.5, 1.4, 1.3, 1.25, 1.2, 1.15, 1.1, 1.05, 1.0):
        tiles, index, maps = [], {}, []
        for off, idx, text in BANNERS:
            img, cols = _banner_cols(text, xs)
            x0 = (cols * 8 - max(x for x, _ in img) - 1) // 2
            pad = (12 - cols) // 2
            words = [None] * 36
            for row in range(3):
                for col in range(cols):
                    data = bytearray(16)
                    for y in range(8):
                        for x in range(8):
                            v = img.get((col * 8 + x - x0, row * 8 + y), 0)
                            data[y * 2] |= (v & 1) << (7 - x)
                            data[y * 2 + 1] |= (v >> 1) << (7 - x)
                    if any(data):
                        if bytes(data) not in index:
                            index[bytes(data)] = len(tiles)
                            tiles.append(bytes(data))
                        words[row * 12 + pad + col] = index[bytes(data)]
            maps.append((off, idx, words))
        if len(tiles) <= len(BANNER_SLOTS):
            return tiles, maps
    raise AssertionError("banners do not fit")


def banner_tiles(b):
    for t in BANNER_SLOTS:
        b[t * 16:t * 16 + 16] = bytes(16)
    for i, data in enumerate(_banner_layout()[0]):
        t = BANNER_SLOTS[i]
        b[t * 16:t * 16 + 16] = data


def banner_tables(rom):
    """ROM edits [(offset, bytes)] for the two banner tables (original rom, for each entry's palette bits)."""
    out = []
    for off, idx, words in _banner_layout()[1]:
        base = off + idx * 72
        attr = next(rom[base + i * 2] | rom[base + i * 2 + 1] << 8 for i in range(36)
                    if rom[base + i * 2] | rom[base + i * 2 + 1]) & 0xFC00
        out.append((base, b"".join((0 if w is None else attr | 0x100 | BANNER_SLOTS[w]).to_bytes(2, "little")
                                   for w in words)))
    return out


# ---- PLAY BALL / CHANGE / GAME SET (4bpp, block CALLS: three 16x2-tile strips, tile n at n*32). Gradient fill by
# row (15 at the top down to 10), outline 9, on 0.
CALLS = 0x0A9A67
CALL_TEXT = ["PLAY BALL", "CHANGE", "GAME SET"]
CALL_W = [119, 87, 104]  # the game shows only the sprites the Japanese word covered (ink x 0..W-1)
CALL_GRAD = [15, 14, 14, 14, 13, 13, 13, 12, 12, 12, 11, 11, 11, 10]


def calls(b):
    for k, text in enumerate(CALL_TEXT):
        m = gfxtext.text_mask(text, bold=True, gap=2)
        h, xs = len(CALL_GRAD), 1.5
        while int(len(m[0]) * xs) + 2 > CALL_W[k]:
            xs -= 0.05
        assert xs >= 1.0, text
        w = int(len(m[0]) * xs)
        x0 = (CALL_W[k] - w) // 2
        ink = {(x0 + x, 1 + y) for y in range(h) for x in range(w) if m[y * len(m) // h][int(x / xs)] == "#"}
        img = {(x + a, y + c): 9 for x, y in ink for a in (-1, 0, 1) for c in (-1, 0, 1)}
        img.update({(x, y): CALL_GRAD[y - 1] for x, y in ink})
        for r in range(2):
            for c in range(16):
                off = ((k * 2 + r) * 16 + c) * 32
                for y in range(8):
                    for x in range(8):
                        gfxtext._put(b, off, x, y, img.get((c * 8 + x, r * 8 + y), 0))


# ---- scoreboard stats header (sprite sheet, 4bpp, 16 tiles a row; the panel is 32x32 sprites: screen x 0-127 =
# tile rows 0-3, x 128-255 = rows 4-7). Kanji colour 1 on 6 at strip rows 8-15; labels in the name font,
# centred on each stats column (screen x).
SCORE_PANEL = 0x08AE43
SCORE_LABELS = [("AB", 76), ("H", 92), ("AVG", 120), ("HR", 140), ("SO", 156), ("SB", 172), ("DP", 188), ("E", 204)]


def score_panel(b):
    import namefont

    def at(sx, y):  # screen x, strip row -> (tile offset, x, y)
        base = 0 if sx < 128 else 0x40
        sx %= 128
        return (base + y // 8 * 16 + sx // 8) * 32, sx % 8, y % 8

    for sx in list(range(64, 128)) + list(range(128, 128 + 90)):
        for y in range(8, 16):
            if gfxtext._get(b, *at(sx, y)) == 1:
                gfxtext._put(b, *at(sx, y), 6)
    for text, cx in SCORE_LABELS:
        w = sum(len(namefont.GLYPHS[c][0]) for c in text) + len(text) - 1
        x = cx - w // 2
        for c in text:
            g = namefont.GLYPHS[c]
            for y, row in enumerate(g[:6]):
                for dx, p in enumerate(row):
                    if p == "#":
                        gfxtext._put(b, *at(x + dx, 9 + y), 1)
            x += len(g[0]) + 1


# ---- substitution panel headers 守備交代 / 代打 / リリーフ / 代走 (BG1 4bpp block BENCH_TILES; 4x4 metatiles raw in ROM
# at BENCH_META, 3 per 12x4 header). Rebuilt on one frame layout (代打's) with 20 fresh tiles each for the text
# rows 1-2, cols 1-10 (checker 0x3D under two lines of name-font capitals, fill 12, shadow 11).
BENCH_TILES, BENCH_META = 0x0C887E, 0xC93BC
BENCH_HEADS = [(11, ["FIELDER", "CHANGE"]), (22, ["PINCH", "HITTER"]), (29, ["RELIEF"]), (35, ["PINCH", "RUNNER"])]
BENCH_FRAME = [[0x0A] + [0x0B] * 10 + [0x13], [0x14] + [None] * 10 + [0x1F], [0x14] + [None] * 10 + [0x1F],
               [0x2A] + [0x2B] * 10 + [0x35]]
BENCH_KEEP = {0x0A, 0x0B, 0x13, 0x14, 0x1F, 0x2A, 0x2B, 0x35, 0x3D}


def _bench_pool():
    """Tiles only the four headers use (frame tiles kept), in order."""
    import struct
    rom = ORIG_ROM()
    head = {k + i for k, _ in BENCH_HEADS for i in range(3)}
    used = {False: set(), True: set()}
    for k in range(40):
        for w in struct.unpack("<16H", rom[BENCH_META + k * 32:BENCH_META + k * 32 + 32]):
            used[k in head].add(w & 0x3FF)
    pool = sorted(used[True] - used[False] - BENCH_KEEP)
    assert len(pool) >= 20 * len(BENCH_HEADS), len(pool)
    return pool


def ORIG_ROM():
    from pathlib import Path
    return (Path(__file__).parents[2] / "rom/Super Famista (Japan).sfc").read_bytes()


def bench_tiles(b):
    import namefont
    pool = _bench_pool()
    checker = bytes(b[0x3D * 32:0x3D * 32 + 32])
    for h, (_, lines) in enumerate(BENCH_HEADS):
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
                            img.setdefault((x + dx + 1, top + y + 1), 11)
                            img[x + dx, top + y] = 12
                x += len(g[0]) + 1
        for i in range(20):
            t = pool[h * 20 + i]
            b[t * 32:t * 32 + 32] = checker
            r, c = divmod(i, 10)
            for y in range(8):
                for x in range(8):
                    v = img.get((c * 8 + x, r * 8 + y))
                    if v:
                        gfxtext._put(b, t * 32, x, y, v)


def bench_meta(rom):
    pool = _bench_pool()
    out = []
    for h, (k, _) in enumerate(BENCH_HEADS):
        cells = [[(BENCH_FRAME[r][c] if BENCH_FRAME[r][c] is not None else pool[h * 20 + (r - 1) * 10 + c - 1])
                  for c in range(12)] for r in range(4)]
        for m in range(3):
            words = [0x1400 | cells[r][m * 4 + c] for r in range(4) for c in range(4)]
            out.append((BENCH_META + (k + m) * 32, b"".join(w.to_bytes(2, "little") for w in words)))
    return out


# ---- title logo (BG1 4bpp tiles LOGO_TILES, 231 tiles; map from metatiles LOGO_META through the index list
# LOGO_INDEX, rows 0-3 of 8 = cells rows 0-15). games/sf1/logo.bin comes from tools/make_logo_sf1.py. The
# English logo goes in metatiles 32-63 (block extended), one per position; the ball and (R) keep their tiles.
LOGO_TILES, LOGO_META, LOGO_INDEX = 0x0F29CA, 0x0F6D08, 0xF7BA6
LOGO_KEEP = [(4, 15), (4, 16), (4, 17), (5, 15), (5, 16), (5, 17)]
LOGO_REG = (12, 27)  # (R) in the original


def _logo():
    from pathlib import Path
    import struct
    d = (Path(__file__).parent / "logo.bin").read_bytes()
    px, pal, reg = d[:256 * 128], d[256 * 128:256 * 128 + 512], tuple(d[-2:])
    rom = ORIG_ROM()
    from famlz import decompress
    meta = struct.unpack("<512H", decompress(rom, LOGO_META)[0][:1024])
    index = struct.unpack("<64H", rom[LOGO_INDEX:LOGO_INDEX + 128])

    def orig_word(r, c):
        return meta[index[(r // 4) * 8 + c // 4] * 16 + (r % 4) * 4 + c % 4]

    keep = {cell: orig_word(*cell) for cell in LOGO_KEEP}
    keep[reg] = orig_word(*LOGO_REG)
    kept_tiles = {w & 0x3FF for w in keep.values()}
    free = [t for t in range(1, 0xE7) if t not in kept_tiles]
    tiles, index_of, words = [], {}, {}
    for r in range(16):
        for c in range(32):
            if (r, c) in keep:
                words[r, c] = keep[r, c]
                continue
            p = pal[r * 32 + c]
            if not p:
                words[r, c] = 0
                continue
            data = bytearray(32)
            for y in range(8):
                for x in range(8):
                    v = px[(r * 8 + y) * 256 + c * 8 + x]
                    for plane in range(4):
                        if v >> plane & 1:
                            data[(plane // 2) * 16 + y * 2 + (plane & 1)] |= 0x80 >> x
            data = bytes(data)
            if data not in index_of:
                index_of[data] = free[len(tiles)]
                tiles.append(data)
            words[r, c] = p << 10 | index_of[data]
    assert len(tiles) <= len(free), f"logo needs {len(tiles)} tiles, {len(free)} free"
    return tiles, index_of, words


def logo_tiles(b):
    tiles, index_of, words = _logo()
    for data, t in index_of.items():
        b[t * 32:t * 32 + 32] = data
    t = words[4, 15] & 0x3FF  # the ball's left tile still holds the tip of スーパー's dash (colours 1-2, x < 3)
    for y in range(8):
        for x in range(3):
            if gfxtext._get(b, t * 32, x, y) in (1, 2):
                gfxtext._put(b, t * 32, x, y, 0)


def logo_meta(b):
    _, _, words = _logo()
    assert len(b) == 32 * 32
    b.extend(bytes(32 * 32))
    for pos in range(32):
        mr, mc = divmod(pos, 8)
        for i in range(16):
            w = words[mr * 4 + i // 4, mc * 4 + i % 4]
            b[(32 + pos) * 32 + i * 2:(32 + pos) * 32 + i * 2 + 2] = w.to_bytes(2, "little")


def logo_index(rom):
    return [(LOGO_INDEX, b"".join((32 + pos).to_bytes(2, "little") for pos in range(32)))]


# ---- League team select パスワード button (sprites, block PW_SPR: 16x16 sprites, tile n at n*32, 64x32 px).
PW_SPR = 0x0950FA
PW_ROWS = [_span(0x80, 0x87), _span(0x90, 0x97), _span(0x88, 0x8F), _span(0x98, 0x9F)]


def _big_ink(text, bold=True, tall=True):
    """Name-font capitals, doubled in height (12 rows) if tall, 2 px strokes if bold: set of (x, y) from (0, 0)."""
    import namefont
    ink, x, k, h = set(), 0, 2 if bold else 1, 2 if tall else 1
    for c in text:
        g = namefont.GLYPHS[c]
        for y, row in enumerate(g[:6]):
            for dx, p in enumerate(row):
                if p == "#":
                    ink |= {(x + dx + a, y * h + e) for a in range(k) for e in range(h)}
        x += len(g[0]) + k
    return ink


def password_button(b):
    import namefont
    pix = list(gfxtext._pixels(PW_ROWS))
    for px, py, t, x, y in pix:
        if 2 <= px < 62 and 2 <= py < 30 and gfxtext._get(b, t * 32, x, y) in (7, 9, 10, 11, 12, 14):
            gfxtext._put(b, t * 32, x, y, 1)
    # name-font capitals, emboldened and doubled in height (Spleen fills the whole 60 px)
    ink = _big_ink("PASSWORD")
    w = max(px for px, _ in ink) + 1
    ink = {(px + (64 - w) // 2, py + 10) for px, py in ink}
    where = {(px, py): (t * 32, x, y) for px, py, t, x, y in pix}
    for py in range(2, 30):  # the old text's outline cut into both borders (x 1 and 62)
        gfxtext._put(b, *where[1, py], 13)
        gfxtext._put(b, *where[62, py], 14)
    for px, py in ink:
        gfxtext._put(b, *where[px + 1, py + 1], 7)
    for px, py in ink:
        gfxtext._put(b, *where[px, py], 10)


# ---- stadium select header 球場を選んで下さい (mode 4 BG1 8bpp, block STADIUM: tile n at n*64; map rows 2-3,
# cols 7-27) over the FAMISTA pattern: nearest-pixel erase of 126 (text) / 120 (shadow).
STADIUM = 0x0C9EA4
STADIUM_HDR = [_span(0x020, 0x033), _span(0x038, 0x04B)]  # cols 7-26


def stadium_header(b):
    gfxtext.BPP = 8
    try:
        erase(b, 0, STADIUM_HDR, glyph=(126, 120), bg=None)
        erase(b, 0, [[0x034]], glyph=(126, 120), bg=None)  # col 27, row 2
        draw(b, 0, STADIUM_HDR, "Choose a stadium", fill=126, outline=120, bold=False, shadow=True)
    finally:
        gfxtext.BPP = 4


# stadium names in the sprite box (block STADIUM_BOX, 16x16 sprites from a 16-tile-wide sheet: 64x80 px)
STADIUM_BOX = 0x08B54E
STADIUM_BOX_ROWS = [_span(t, t + 7) for t in (0x00, 0x10, 0x08, 0x18, 0x20, 0x30, 0x28, 0x38, 0x40, 0x50)]
STADIUM_NAMES = [("DOME", 9, 15), ("MARINE", 10, 32), ("ROKKO", 11, 47)]  # text, colour, top row


def stadium_names(b):
    import namefont
    pix = list(gfxtext._pixels(STADIUM_BOX_ROWS))
    where = {(px, py): (t * 32, x, y) for px, py, t, x, y in pix}
    for px, py, t, x, y in pix:
        if 20 <= px < 58 and 12 <= py < 60 and gfxtext._get(b, t * 32, x, y) in (5, 9, 10, 11):
            gfxtext._put(b, t * 32, x, y, 15)
    for text, colour, top in STADIUM_NAMES:
        ink, x = set(), 0
        for c in text:
            g = namefont.GLYPHS[c]
            for yy in range(9):  # 6 rows stretched to 9
                row = g[yy * 6 // 9]
                ink |= {(x + dx, yy) for dx, p in enumerate(row) if p == "#"}
            x += len(g[0]) + 1
        x0 = 22 + (36 - x + 1) // 2
        for px, py in ink:
            gfxtext._put(b, *where[x0 + px + 1, top + py + 1], 5)
        for px, py in ink:
            gfxtext._put(b, *where[x0 + px, top + py], colour)


# ---- OPTIONS: header ルールを設定して下さい (BG1 block OPT_TILES, tile n at n*32; map = raw metatiles OPT_META, the
# header is rows 0-1 of metatiles 1-6 = map rows 4-5, cols 4-27), labels and values (sprite sheet OPT_SPR, 16x16
# sprites; labels colour 1 / shadow 2 on 0, values blue 2 / dark 3 on grey 1).
OPT_TILES, OPT_META, OPT_SPR = 0x0D51F1, 0xBF123, 0x08F75F
OPT_HEADER = "Set the rules"
OPT_POOL = list(range(0x01, 0x28))  # header-only tiles (0x28+ are the value boxes)
OPT_LABELS = [([0x40, 0x42, 0x44, 0x46, 0x48], "INNINGS"), ([0x4A, 0x4C, 0x4E, 0x60, 0x62], "ERRORS"),
              ([0x64, 0x66, 0x68, 0x6A], "MERCY"), ([0xC8, 0xCA, 0xCC, 0xCE], "STEREO")]
OPT_VALUES = [([0x2C], "INN"), ([0x2E], "RUN"), ([0x24, 0x26], "ON"), ([0x28, 0x2A], "OFF")]


def _sprite_rows(sprites):
    return [[t + d for t in sprites for d in (0, 1)], [t + 16 + d for t in sprites for d in (0, 1)]]


def _opt_layout():
    cols = (len(gfxtext.text_mask(OPT_HEADER, bold=False)[0]) + 2 + 7) // 8
    c0 = 4 + (24 - cols) // 2
    return c0, cols


def opt_tiles(b):
    c0, cols = _opt_layout()
    assert 2 * cols <= len(OPT_POOL)
    for t in OPT_POOL:
        b[t * 32:t * 32 + 32] = bytes(32)
    rows = [OPT_POOL[:cols], OPT_POOL[cols:2 * cols]]
    draw(b, 0, rows, OPT_HEADER, fill=1, outline=2, bold=False, shadow=True)


def opt_meta(rom):
    c0, cols = _opt_layout()
    out = []
    for m in range(1, 7):
        base = OPT_META + m * 32
        words = [rom[base + i * 2] | rom[base + i * 2 + 1] << 8 for i in range(16)]
        for r in range(2):
            for c in range(4):
                col = 4 + (m - 1) * 4 + c
                k = col - c0
                words[r * 4 + c] = 0x1800 | (OPT_POOL[r * cols + k] if 0 <= k < cols else 0)
        out.append((base, b"".join(w.to_bytes(2, "little") for w in words)))
    return out


def opt_sprites(b):
    import namefont
    for sprites, text in OPT_LABELS:
        rows = _sprite_rows(sprites)
        for t in sum(rows, []):
            erase(b, 0, [[t]], glyph=(1, 2), bg=0)
        draw(b, 0, rows, text, fill=1, outline=2, bold=False, shadow=True, align="right")
    for sprites, text in OPT_VALUES:
        rows = _sprite_rows(sprites)
        for t in sum(rows, []):
            erase(b, 0, [[t]], glyph=(2, 3, 4, 5, 6), bg=1)
        if len(sprites) == 2:
            draw(b, 0, rows, text, fill=2, outline=3, bold=True, shadow=True)
            continue
        where = {(px, py): (t * 32, x, y) for px, py, t, x, y in gfxtext._pixels(rows)}
        w = sum(len(namefont.GLYPHS[c][0]) for c in text) + len(text) - 1
        x = (16 - w) // 2
        for c in text:
            g = namefont.GLYPHS[c]
            for yy, row in enumerate(g[:6]):
                for dx, p in enumerate(row):
                    if p == "#":
                        gfxtext._put(b, *where[x + dx, 5 + yy], 2)
            x += len(g[0]) + 1


# ---- All-Star vote results: position plates. Sprite sheet in WRAM $7F0000 = blocks PLATE_A + PLATE_B (16 tiles
# wide, 4bpp); a plate is 4 tile rows high and w tiles wide starting at linear column L0 of a 4-row band
# (band = L // 16). Plate text colour 7 with shadow 8, on fill 4. The game's upload frames ($00:D876..) for
# 2B/3B/LF/CF sent only 8 tiles and reused the previous plate's right end (the same 手); PLATE_DMA widens them to
# their own full 12 tiles, which the sheet already holds.
PLATE_A, PLATE_B = 0x085129, 0x09E278
PLATES = [(8, 8, "PITCHER"), (16, 8, "CATCHER"), (24, 12, "FIRST BASE"), (36, 12, "SECOND BASE"),
          (48, 12, "THIRD BASE"), (88, 12, "SHORTSTOP"), (64, 12, "LEFT FIELD"), (100, 12, "CENTER FIELD"),
          (76, 12, "RIGHT FIELD")]
PLATE_DMA = [0x58F4, 0x591E, 0x599A, 0x59C4]  # first piece of the 4-piece frames for 2B, 3B, LF, CF
# Manager's-picks plates 控え投手 / 控え野手 (32x32, inner 24x24): baseball's "bench arms" / "bench bats"
BENCH_PLATES = [(0, ("BENCH", "ARMS")), (4, ("BENCH", "BATS"))]


def bench_plates(b):
    for col, lines in BENCH_PLATES:
        rows = [[r * 16 + col + c for c in range(4)] for r in range(4)]
        where = {(px, py): (t * 32, x, y) for px, py, t, x, y in gfxtext._pixels(rows)}
        for at in where.values():
            if gfxtext._get(b, *at) in (7, 8):
                gfxtext._put(b, *at, 4)
        for i, text in enumerate(lines):
            ink = _big_ink(text, bold=False, tall=False)
            w = max(px for px, _ in ink) + 1
            for colour, d in ((8, 1), (7, 0)):
                for px, py in ink:
                    gfxtext._put(b, *where[px + 4 + (24 - w) // 2 + d, py + 8 + i * 10 + d], colour)


def plates(b, half):
    if half == 0:
        bench_plates(b)
    for L0, w, text in PLATES:
        where = {}
        for c in range(w):
            band, col = divmod(L0 + c, 16)
            for r in range(4):
                t = (band * 4 + r) * 16 + col
                if t // 256 != half:
                    break
                for y in range(8):
                    for x in range(8):
                        where[c * 8 + x, r * 8 + y] = ((t % 256) * 32, x, y)
        if not where:
            continue
        assert len(where) == w * 8 * 32, f"plate {text} spans both blocks"
        for at in where.values():
            if gfxtext._get(b, *at) in (7, 8):
                gfxtext._put(b, *at, 4)
        ink = _big_ink(text)
        tw = max(px for px, _ in ink) + 1
        for px, py in ink:
            gfxtext._put(b, *where[px + (w * 8 - tw) // 2 + 1, py + 11], 8)
        for px, py in ink:
            gfxtext._put(b, *where[px + (w * 8 - tw) // 2, py + 10], 7)


# All-Star headers: sprite block ALLSTAR_HDR (16x16 sprites, 16-tile-wide sheet, text 12 / shadow 13 on 0). The
# three headers are consecutive runs of sprites: 13, 12, 12 (sprite n = tile n // 8 * 32 + n % 8 * 2).
ALLSTAR_HDR = 0x098BD7
ALLSTAR_TITLES = [(0, 13, "All-Star Fan Vote Results"), (13, 12, "All-Star Roster"),
                  (25, 12, "All-Star Manager's Picks")]


def allstar_headers(b):
    for first, n, text in ALLSTAR_TITLES:
        rows = _sprite_rows([k // 8 * 32 + k % 8 * 2 for k in range(first, first + n)])
        erase(b, 0, rows, glyph=(12, 13), bg=0)
        draw(b, 0, rows, text, fill=12, outline=13, bold=False, shadow=True)


# All-Star roster: position tags (BG1 block ROSTER_TILES, tile n at n*32; map from raw metatiles ROSTER_META).
# A tag is map cols 14-17 of one row (text 12 on grey 5); the Japanese shared tiles between rows (手, 塁手, 翼手), so
# each tag gets two text tiles of its own for cols 15-16 and the blank 0x37 for cols 14 and 17.
ROSTER_TILES, ROSTER_META = 0x0C6851, 0xC6F8E
ROSTER_TAGS = [("P", 44, 0), ("C", 44, 2), ("1B", 47, 0), ("2B", 47, 2), ("3B", 50, 0), ("SS", 50, 2),
               ("LF", 52, 0), ("CF", 52, 2), ("RF", 57, 0)]  # text, left metatile (right = +1), metatile row
ROSTER_TEXT = [0x38, 0x39] + list(range(0x3E, 0x52))  # the old tag text tiles (0x3A-0x3D are the frame)


def roster_tags(b):
    for t in ROSTER_TEXT:
        erase(b, 0, [[t]], glyph=(12,), bg=5)
    for k, (text, _, _) in enumerate(ROSTER_TAGS):
        rows = [ROSTER_TEXT[2 * k:2 * k + 2]]
        where = {(px, py): (t * 32, x, y) for px, py, t, x, y in gfxtext._pixels(rows)}
        ink = _big_ink(text, tall=False)
        w = max(px for px, _ in ink) + 1
        for px, py in ink:
            gfxtext._put(b, *where[px + (16 - w) // 2, py + 1], 12)


def roster_meta(rom):
    out = []
    for k, (_, left, row) in enumerate(ROSTER_TAGS):
        a, b = ROSTER_TEXT[2 * k:2 * k + 2]
        for m, cells in ((left, {2: 0x37, 3: a}), (left + 1, {0: b, 1: 0x37})):
            for c, tile in cells.items():
                off = ROSTER_META + m * 32 + (row * 4 + c) * 2
                old = rom[off] | rom[off + 1] << 8
                assert old & 0xFC00 == 0x0C00 and 0x37 <= old & 0x3FF <= 0x51, f"roster tag cell {off:#x}"
                out.append((off, (0x0C00 | tile).to_bytes(2, "little")))
    return out


# All-Star team select header チームを選んで下さい: mode 3 BG1 8bpp block ALLSTAR_SEL (tile n at n*64), map rows 4-5,
# cols 6-25, text 113 / shadow 111 between two bars.
ALLSTAR_SEL = 0x0D9163
ALLSTAR_SEL_ROWS = [list(range(0x01, 0x15)), list(range(0x18, 0x2C))]


def allstar_select(b):
    gfxtext.BPP = 8
    try:
        erase(b, 0, ALLSTAR_SEL_ROWS, glyph=(113, 111), bg=0)
        draw(b, 0, ALLSTAR_SEL_ROWS, "Choose a team", fill=113, outline=111, bold=False, shadow=True)
    finally:
        gfxtext.BPP = 4


# At-bat result badges (BG3 2bpp block BADGES, glyph k = tiles 4k..4k+3: TL TR BL BR). A badge is a left glyph
# (direction, or the first half of a fixed pair) + a right glyph (result); text 1 / shadow 2 on fill 3.
# 三振 strikeout = "S" | "O" across the join; 四球 / 死球 put BB / HBP in the left half (球 left blank);
# 走本 = inside-the-park home run (IP HR).
BADGES = 0x0BF403
BADGE_TEXT = ["LF", "RF", "CF", "IF", ">S", ">BB", ">HBP", "IP",  # 左 右 中 内 三 四 死 走 (left)
              "HR", "1B", "2B", "3B", "E", "<O", "DP", "FLY", "GO", ""]  # 本 安 2 3 失 振 併 飛 ゴ 球 (right)


def badges(b):
    for k, text in enumerate(BADGE_TEXT):
        left = k < 8
        x0, x1 = (2, 16) if left else (0, 14)
        cells = {}
        for X in range(16):
            for Y in range(16):
                t = 4 * k + (X >= 8) + 2 * (Y >= 8)
                cells[X, Y] = (t * 16, X % 8, Y % 8)
        gfxtext.BPP = 2
        try:
            for X in range(x0, x1):
                for Y in range(1, 15):
                    if gfxtext._get(b, *cells[X, Y]) in (1, 2):
                        gfxtext._put(b, *cells[X, Y], 3)
            align, text = (text[0], text[1:]) if text and text[0] in "<>" else ("", text)
            if not text:
                continue
            ink = _big_ink(text, bold=False)
            w = max(px for px, _ in ink) + 1
            assert w <= x1 - x0 - 1, f"badge {text}: {w} px"
            x = {">": x1 - 1 - w, "<": x0 + 1}.get(align, x0 + (x1 - x0 - 1 - w) // 2)
            for colour, d in ((2, 1), (1, 0)):
                for px, py in ink:
                    gfxtext._put(b, *cells[x + px + d, 2 + py + d], colour)
        finally:
            gfxtext.BPP = 4


# ---- 野球ニュース logo on the news-desk screen before the newspaper: five 32x32 sprites (block NEWS_SPR, OBJ
# tile n at n*32) on a brick wall. Tiles $44.. are a clean panel (also used by the wall elsewhere): copy it over
# the logo's four other panels, then draw the English logo: italic white capitals, grey lower half, dark shadow.
NEWS_SPR = 0x08D605
NEWS_PANELS = [0x48, 0x4C, 0x88, 0x8C]   # x = 64..191 on screen; the clean panel $44 is x = 32


def news_logo(b):
    def at(X, Y):                         # pixel of the logo strip (X 0-127 over NEWS_PANELS) -> (offset, x, y)
        t = NEWS_PANELS[X // 32] + Y // 8 * 16 + X % 32 // 8
        return t * 32, X % 8, Y % 8
    for base in NEWS_PANELS:
        for r in range(4):
            b[(base + r * 16) * 32:(base + r * 16 + 4) * 32] = b[(0x44 + r * 16) * 32:(0x44 + r * 16 + 4) * 32]
    m = gfxtext.text_mask("BASEBALL NEWS", bold=False, gap=1)    # Spleen capitals, stretched 1.5x in height
    h = len(m) * 3 // 2
    ink = {(px, py) for py in range(h) for px, p in enumerate(m[py * 2 // 3]) if p == "#"}
    ink = {(px + (h - 1 - py) // 4, py) for px, py in ink}      # italic
    w = max(px for px, _ in ink) + 1
    x0, y0 = (128 - w - 2) // 2, 4
    assert w + 2 <= 128 and y0 + h + 2 <= 28, f"news logo {w}x{h}"
    for px, py in ink:                                            # shadow 2 px down-right, then the letters
        for d in (1, 2):
            gfxtext._put(b, *at(x0 + px + d, y0 + py + d), 3)
    for px, py in ink:
        gfxtext._put(b, *at(x0 + px, y0 + py), 4 if py < h // 2 else 5)


# ---- lottery: the winning card's red 当 badge -> WIN. The card is four 16x16 sprites, OBJ tiles $60/$62/$64/$66
# (block LOT_SPR holds OBJ tile n at (n - $40) * 32); the badge is card px rows 8-23, cols 4-19 (red $A, glyph 4).
LOT_SPR = 0x08A883
WIN = ["#...#.#.#..#", "#...#.#.##.#", "#.#.#.#.#.##", "#.#.#.#.#..#", ".#.#..#.#..#"]


def lot_badge(b):
    def at(X, Y):
        t = (0x60, 0x62, 0x64, 0x66)[Y // 16 * 2 + X // 16] + Y % 16 // 8 * 16 + X % 16 // 8
        return (t - 0x40) * 32, X % 8, Y % 8
    for Y in range(12, 20):
        for X in range(6, 18):
            if gfxtext._get(b, *at(X, Y)) == 4:
                gfxtext._put(b, *at(X, Y), 0xA)
    for y, row in enumerate(WIN):
        for x, p in enumerate(row):
            if p == "#":
                gfxtext._put(b, *at(6 + x, 13 + y), 4)


def plate_dma(rom):
    out = []
    for first in PLATE_DMA:
        for k in range(4):
            p = first + k * 10
            assert rom[p:p + 2] == bytes((0, 0x60 + k)) and rom[p + 8:p + 10] == b"\x00\x01", f"plate frame {p:#x}"
            out.append((p + 8, b"\x80\x01"))
    return out


EDITS = [(MENU_TILES, menu_tiles), (MENU_MAP, menu_map), (TEAM_TILES, team_tiles), (OVALS, ovals),
         (ALLSTAR_OVAL, allstar_oval), (LINEUP_TILES, lineup_tiles), (LINEUP_MAP, lineup_map),
         (DRAFT_SPR, draft_sprites), (HALL_TILES, hall_tiles), (HALL_META, hall_meta),
         (BANNER_TILES, banner_tiles), (CALLS, calls), (SCORE_PANEL, score_panel), (BENCH_TILES, bench_tiles),
         (LOGO_TILES, logo_tiles), (LOGO_META, logo_meta), (PW_SPR, password_button),
         (STADIUM, stadium_header), (STADIUM_BOX, stadium_names), (OPT_TILES, opt_tiles), (OPT_SPR, opt_sprites),
         (PLATE_A, lambda b: plates(b, 0)), (PLATE_B, lambda b: plates(b, 1)),
         (ALLSTAR_HDR, allstar_headers), (ROSTER_TILES, roster_tags),
         (ALLSTAR_SEL, allstar_select), (BADGES, badges), (NEWS_SPR, news_logo), (LOT_SPR, lot_badge)]
ROM_EDITS = [banner_tables, bench_meta, logo_index, opt_meta, plate_dma, roster_meta]
