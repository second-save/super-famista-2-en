"""SF2 hero name entry (docs/re/sf2.md): the kana grid becomes Latin letters.

Two BG1 screens (64-wide map; the カナ button scrolls between them), built from 4x4 metatiles: index lists
$1F:AA5A (page 1, was hiragana) / $1F:AADA (page 2, was katakana), defs $1B:D5E0 (raw ROM, 16 entries each,
row-major), tiles in LZ block $18:DA1C (4bpp, tile n at n*32). Cell (row r 0-4, column c 0-10 left to right) is
the 8x16 pair of map rows 8+2r / 9+2r, map column 5+2c; its code comes from the table $04:F87C
(64 words per page; index 1 + (10 - c) * 5 + r).
"""
from text import code, _bdf

TILES = 0x0C5A1C
DEFS, IDX = 0x0DD5E0, (0x0FAA5A, 0x0FAADA)
TABLE = 0x2787C
INK, PAPER = 7, 4
PAGES = (["ABCDEFGHIJK", "LMNOPQRSTUV", "WXYZ.,'-!?&", "0123456789 ", "           "],
         ["abcdefghijk", "lmnopqrstuv", "wxyz.,'-!?&", "0123456789 ", "           "])
# control row (map rows 18-19): text at map column, by page. ゛ (col 20) and ゜ (col 22) are blanked; SP stays.
CONTROLS = ([(6, "END"), (11, "DEL"), (16, "ab")], [(6, "END"), (11, "DEL"), (16, "AB")])
BLANKED = (20, 22)
KEEP = (23, 24)  # SP


def _maps(rom):
    """Both screens as 32x32 lists of entries, and each map cell's (metatile list offset, def entry offset)."""
    out = []
    for idx in IDX:
        m = [[0] * 32 for _ in range(32)]
        where = {}
        for k in range(64):
            mt = rom[idx + 2 * k] | rom[idx + 2 * k + 1] << 8
            for y in range(4):
                for x in range(4):
                    at = DEFS + mt * 32 + (y * 4 + x) * 2
                    r, c = (k // 8) * 4 + y, (k % 8) * 4 + x
                    m[r][c] = rom[at] | rom[at + 1] << 8
                    where[r, c] = at
        out.append((m, where))
    return out


def _cells():
    """Map positions (row, col) the redraw owns: the 55 cells' two tiles and the control row."""
    own = {(8 + 2 * r + h, 5 + 2 * c) for r in range(5) for c in range(11) for h in (0, 1)}
    own |= {(18 + h, c) for h in (0, 1) for c in range(6, 23)}
    own |= {(7, 5 + 2 * c) for c in range(11)}  # tops of the first kana row (marks above the new letters)
    return own


def plan(rom):
    """-> (tile pixel writes {tile: 8x8 rows}, def entry writes {offset: entry}, table bytes)."""
    maps = _maps(rom)
    own = _cells()
    outside = {e & 0x3FF for m, _ in maps for r in range(32) for c in range(32) if (r, c) not in own for e in [m[r][c]]}
    pool = sorted({m[r][c] & 0x3FF for m, _ in maps for r, c in own} - outside)
    blank = maps[0][0][8][6] & 0x3FF          # the gap between two cells
    assert blank in outside
    glyphs = sorted({ch for p in PAGES for row in p for ch in row if ch != " "} |
                    {ch for page in CONTROLS for _, s in page for ch in s})
    assert 2 * len(glyphs) <= len(pool), (len(glyphs), len(pool))
    font = _bdf()
    tiles, slot = {}, {}
    for i, ch in enumerate(glyphs):
        top, bot = pool[2 * i], pool[2 * i + 1]
        rows = list(font[ord(ch)][2:]) + [0, 0]  # 2 px higher: the kana sit at the cell's top
        tiles[top] = [[INK if rows[y] >> (7 - x) & 1 else PAPER for x in range(8)] for y in range(8)]
        tiles[bot] = [[INK if rows[8 + y] >> (7 - x) & 1 else PAPER for x in range(8)] for y in range(8)]
        slot[ch] = (top, bot)
    defs = {}
    for page, (m, where) in enumerate(maps):
        def put(r, c, tile):
            defs[where[r, c]] = (m[r][c] & 0xFC00) | tile
        for r, line in enumerate(PAGES[page]):
            for c, ch in enumerate(line):
                top, bot = slot[ch] if ch != " " else (blank, blank)
                put(8 + 2 * r, 5 + 2 * c, top)
                put(9 + 2 * r, 5 + 2 * c, bot)
        for c in range(11):
            put(7, 5 + 2 * c, blank)
        for c in range(6, 23):
            if c not in KEEP:
                put(18, c, blank)
                put(19, c, blank)
        for col, s in CONTROLS[page]:
            for k, ch in enumerate(s):
                put(18, col + k, slot[ch][0])
                put(19, col + k, slot[ch][1])
    table = bytearray(512)  # words 128-255 = the ゛ variants (index | $80): zero = no-op on Latin letters
    for page, rows in enumerate(PAGES):
        for r, line in enumerate(rows):
            for c, ch in enumerate(line):
                i = 1 + (10 - c) * 5 + r
                table[page * 128 + 2 * i:page * 128 + 2 * i + 2] = code(ch).to_bytes(2, "little")
    return tiles, defs, bytes(table)


def tile_edit(tiles):
    """Block edit for lzpatch.edit_block: write 4bpp tiles."""
    def fn(b):
        for t, px in tiles.items():
            o = t * 32
            b[o:o + 32] = bytes(32)
            for y in range(8):
                for x in range(8):
                    for plane in range(4):
                        if px[y][x] >> plane & 1:
                            b[o + (plane // 2) * 16 + y * 2 + (plane & 1)] |= 1 << (7 - x)
    return fn
