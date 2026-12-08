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


EDITS = [(MENU_TILES, menu_tiles), (MENU_MAP, menu_map), (TEAM_TILES, team_tiles), (OVALS, ovals),
         (ALLSTAR_OVAL, allstar_oval), (LINEUP_TILES, lineup_tiles), (LINEUP_MAP, lineup_map)]
