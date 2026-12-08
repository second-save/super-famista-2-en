"""SF1 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf1.py.

Each entry of EDITS is (source file offset of the LZ block, function(block bytearray)). The build decompresses
the block, runs the function, recompresses it to expanded ROM and repoints every loader (tools/lzcat.py).
Tile rectangles were captured from VRAM dumps with `python3 tools/gfxtext.py rect ...`.
"""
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


EDITS = [(MENU_TILES, menu_tiles), (MENU_MAP, menu_map)]
