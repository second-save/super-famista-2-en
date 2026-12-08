"""SF2 hero name entry (docs/re/sf2.md): the kana grid becomes Latin letters, and the hero password alphabet with it.

Two BG1 screens (64-wide map; the カナ button scrolls between them), built from 4x4 metatiles: index lists
$1F:AA5A (page 1, was hiragana) / $1F:AADA (page 2, was katakana), defs $1B:D5E0 (raw ROM, 16 entries each,
row-major), tiles in LZ block $18:DA1C (4bpp, tile n at n*32). Cell (row r 0-4, column c 0-10 left to right) is
the 8x16 pair of map rows 8+2r / 9+2r, map column 5+2c.

Grid index i = 1 + (10 - c) * 5 + r, + $40 on page 2; the ゛ key turns the last char's index into i | $80, ゜ into
i | $100 (no-op when the table word is 0). Tables, all by grid index (0-$17F):
  $04:F87C words: font code typed;  $04:EE18 bytes: hero-name byte (charmap $05:FB40 -> code);
  $04:EF98 bytes: hero password value 0-161 ($80 = not allowed). $04:F118 words: password value -> font code.
The password is 7 symbols of 0-161 (bit fields + checksum, $02:E3D9 encodes, $02:FCE2 decodes), so it needs 162
symbols: 94 printable ASCII on the grid + the 68 marked letters (text.MARKED: letter + ´ key = old ゛, ¨ = old ゜).
"""
from text import code, glyph, mcode, MARKED, MARK_BYTE

TILES = 0x0C5A1C
DEFS, IDX = 0x0DD5E0, (0x0FAA5A, 0x0FAADA)
GRID, NAMEBYTE, PWVALUE, PWCODE = 0x2787C, 0x26E18, 0x26F98, 0x27118
INK, PAPER = 7, 4
PAGES = (["ABCDEFGHIJK", "LMNOPQRSTUV", "WXYZ0123456", "789.,'-!?&(", ')/:;+=*#%"@'],
         ["abcdefghijk", "lmnopqrstuv", "wxyz0123456", "789$<>[]\\^_", "`{|}~      "])
# control row (map rows 18-19): text at map column, by page; SP (cols 23-24) stays.
CONTROLS = ([(6, "END"), (11, "DEL"), (16, "ab"), (20, "´"), (22, "¨")],
            [(6, "END"), (11, "DEL"), (16, "AB"), (20, "´"), (22, "¨")])
KEEP = (23, 24)
LABELS = {"´": [0b00001110, 0b00011100, 0b00111000, 0b01110000],     # key labels, bigger than the marks
          "¨": [0b01100110, 0b01100110, 0b01100110]}
SYMBOLS = ([(c, None) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789"] +
           [(c, None) for c in "!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~"] + MARKED)  # password value -> symbol
assert len(SYMBOLS) == 162 and len(set(SYMBOLS)) == 162


def _maps(rom):
    """Both screens as 32x32 lists of entries, and each map cell's def entry offset."""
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


def _rows(ch):
    if ch in LABELS:
        return [0] * 4 + LABELS[ch] + [0] * (12 - len(LABELS[ch]))
    return glyph(ch)[2:] + [0, 0]  # 2 px higher: the kana sat at the cell's top


def _px(rows):
    return [[INK if rows[y] >> (7 - x) & 1 else PAPER for x in range(8)] for y in range(len(rows))]


def tables():
    """{file offset: bytes} for the four grid-index tables."""
    grid, namebyte, pwvalue = bytearray(0x300), bytearray(0x180), bytearray([0x80] * 0x180)
    value = {s: v for v, s in enumerate(SYMBOLS)}
    for page, rows in enumerate(PAGES):
        for r, line in enumerate(rows):
            for c, ch in enumerate(line):
                if ch == " ":
                    continue
                i = 1 + (10 - c) * 5 + r + 0x40 * page
                variants = [(i, ch, None, code(ch), ord(ch))]
                for flag, mark in ((0x80, "´"), (0x100, "¨")):
                    if (ch, mark) in MARKED:
                        variants.append((i | flag, ch, mark, mcode(ch, mark), MARK_BYTE + MARKED.index((ch, mark))))
                for j, c0, mark, fc, nb in variants:
                    grid[2 * j:2 * j + 2] = fc.to_bytes(2, "little")
                    namebyte[j] = nb
                    pwvalue[j] = value[c0, mark]
    pwcode = b"".join((code(c) if m is None else mcode(c, m)).to_bytes(2, "little") for c, m in SYMBOLS)
    return {GRID: bytes(grid), NAMEBYTE: bytes(namebyte), PWVALUE: bytes(pwvalue), PWCODE: pwcode}


def plan(rom):
    """-> (tile pixel writes {tile: 8x8 rows}, def entry writes {offset: entry}, table writes {offset: bytes})."""
    maps = _maps(rom)
    own = _cells()
    outside = {e & 0x3FF for m, _ in maps for r in range(32) for c in range(32) if (r, c) not in own for e in [m[r][c]]}
    pool = sorted({m[r][c] & 0x3FF for m, _ in maps for r, c in own} - outside)
    blank = maps[0][0][8][6] & 0x3FF          # the gap between two cells
    assert blank in outside
    glyphs = sorted({ch for p in PAGES for row in p for ch in row if ch != " "} |
                    {ch for page in CONTROLS for _, s in page for ch in s})
    assert 2 * len(glyphs) <= len(pool), (len(glyphs), len(pool))
    tiles, slot = {}, {}
    for i, ch in enumerate(glyphs):
        top, bot = pool[2 * i], pool[2 * i + 1]
        px = _px(_rows(ch))
        tiles[top], tiles[bot] = px[:8], px[8:]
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
    return tiles, defs, tables()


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
