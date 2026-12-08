"""SF3 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf3.py.

edits(orig) -> {source offset of an LZ block: edit function, or (function, descriptor offsets)}; the build
recompresses each edited block to expanded ROM and repoints its loaders: `$01:804F` immediates (lzcat.sites3) and
the descriptors of the resumable decompressor `$03:A7ED` (+3 address, +5 bank; logged by tools/lua/lzlog2.lua).
BG maps of menu-type screens come from the metatile expander `$03:A75A` (tools/lua/metalog3.lua): index lists in
raw ROM (8 metatiles per row), 4x4 defs in an LZ block; games/sf2/gfx.py Meta edits them.
Workflow per screen: ppudump -> tools/maprows.py (map) -> find the tiles in work/sf3/lz_blocks (tools/lzdump.py)
-> `tools/gfxtext.py preview` (colours).
"""
from famlz import decompress
from gfxtext import _get, _pixels, _put, draw, erase
from sf2mod import load

Meta, span = load("gfx").Meta, load("gfx").span   # SF2's metatile map editor: same 4x4 format


def lorom(addr):
    return (addr >> 16 & 0x7F) << 15 | addr & 0x7FFF


# ---- main menu: BG1 tiles LZ $8D:C551 (desc $03:BC15, tile n at n*32), defs LZ $9D:AD63 (desc $03:BC6D) -> $7F:0200,
# index $1F:BD60 (8 x 8 metatiles). Header メニューを選んで下さい = tiles $01-$2A on rows 1-2, cols 5-26 (two blank
# cells in row 1): glyph 5, shadow 6, on 0. English: rows 1-2, cols 5-25 get tiles $01-$2A row-major.
MENU_TILES, MENU_DEFS, MENU_IDX = 0x06C551, 0x0EAD63, 0x0FBD60
MENU_DESC = {MENU_TILES: [0x1BC15], MENU_DEFS: [0x1BC6D]}
# Metas edited with one index list assert each edited metatile is used once there; another list that shares the
# defs block (team select / DH screen) must be passed too: list them all in HEADERS rows of the same defs.


def header(meta, row, c0, c1, pool, clear=(4, 27)):
    """A 2-row header strip: cols clear on rows row, row+1 -> blank, then c0..c1 get tiles from pool row-major.
    Returns the rect's entries for draw()."""
    tiles = list(pool)
    assert len(tiles) >= 2 * (c1 - c0 + 1), "pool too small"
    for h in (0, 1):
        for c in range(clear[0], clear[1] + 1):
            meta.set(0, row + h, c, tiles.pop(0) if c0 <= c <= c1 else 0)
    return meta.rect(0, row, c0, row + 1, c1)


# Screen headers "Xを選んで下さい" in one style (2 tile rows, glyph + drop shadow on 0): each header's tiles are
# re-laid row-major over cols c0..c1 (the original leaves blank cells inside) and redrawn.
# (name, tiles LZ, defs LZ, index list, row, c0, c1, tile pool, glyph, shadow, English)
HEADERS = [
    ("menu", MENU_TILES, MENU_DEFS, MENU_IDX, 1, 5, 25, span(0x01, 0x2A), 5, 6, "MENU SELECT"),
    ("team", 0x07A761, 0x0ECD12, 0x0FBE60, 1, 7, 24, span(0x01, 0x25), 1, 10, "TEAM SELECT"),
]
DESCRIPTORS = {**MENU_DESC, 0x07A761: [0x0D771], 0x0ECD12: [0x0D79A], 0x0CC3F3: [0x18318]}


def headers(orig):
    """{src: [edit fns]} for every header; metas are shared per defs block."""
    out, metas = {}, {}
    for name, tsrc, dsrc, idx, row, c0, c1, pool, glyph, shadow, text in HEADERS:
        meta = metas.setdefault(dsrc, Meta(orig, (idx,), bytearray(decompress(orig, dsrc)[0])))
        rect = header(meta, row, c0, c1, pool)

        def tiles(b, rect=rect, pool=pool, glyph=glyph, shadow=shadow, text=text):
            for t in pool:
                erase(b, 0, [[t]], glyph=(glyph, shadow), bg=0)
            draw(b, 0, rect, text, fill=glyph, outline=shadow, shadow=True)
        out.setdefault(tsrc, []).append(tiles)
    for dsrc, meta in metas.items():
        def defs(b, meta=meta):
            b[:] = meta.defs
        out.setdefault(dsrc, []).append(defs)
    return out


# Team name plates (team select, VS bar): BG3 2bpp LZ $99:C3F3, team k = tiles 12k.. (6 top, 6 bottom), 48x16,
# fill 3 outlined 1 on 0, as SF2's captions. Plate order (not the team ids): as read off the original block.
TEAM_PLATES = 0x0CC3F3
TEAM_NAMES = ["ALL/PACIFIC", "ALL/CENTRAL", "DRAGONS", "CARP", "SWALLOWS", "BUFFALOES", "GIANTS", "BAYSTARS",
              "LIONS", "BLUE WAVE", "MARINES", "FIGHTERS", "TIGERS", "HAWKS", "NAMCO/STARS",
              "RUNNERS",    # アッシーズ (as SF2)
              "SLUGGERS",   # カットバス (as SF2: かっとばす)
              "JOKERS"]     # ウケローズ (ウケる: get laughs)


def team_plates(orig):
    caption_px = load("gfx").caption_px

    def fn(b):
        for k, text in enumerate(TEAM_NAMES):
            px = caption_px(text)
            for h in (0, 1):
                for c in range(6):
                    o = (12 * k + h * 6 + c) * 16
                    for y in range(8):
                        row = px[h * 8 + y][c * 8:c * 8 + 8]
                        b[o + 2 * y] = sum((v & 1) << (7 - x) for x, v in enumerate(row))
                        b[o + 2 * y + 1] = sum((v >> 1) << (7 - x) for x, v in enumerate(row))
    return {TEAM_PLATES: [fn]}


# Common sprite sheet (LZ $98:CF19, OBJ tile n at n*32; site 0x00DACD + desc $03:BDCB): order-screen plates.
# 先攻 / 後攻: 16x32 (tiles $24,$26 / $28,$2A stacked), DH有 / DH無: 48x16 ($C6 / $CC). Ink b (shade c) on 9.
SPR_SHEET = 0x0C4F19
SPR_DESC = {SPR_SHEET: [0x1BDCB]}


def _letters(b, rows, text, ink, x0, y0):
    """namefont capitals (6 px tall) at rect pixel (x0, y0), left to right."""
    import namefont
    where = {(px, py): (t * 32, x, y) for px, py, t, x, y in _pixels(rows)}
    for c in text:
        g = namefont.GLYPHS[c]
        for yy, row in enumerate(g[:6]):
            for dx, p in enumerate(row):
                if p == "#":
                    _put(b, *where[x0 + dx, y0 + yy], ink)
        x0 += len(g[0]) + 1


def _width(text):
    import namefont
    return sum(len(namefont.GLYPHS[c][0]) for c in text) + len(text) - 1


def _wipe(b, rows, glyph, bg, x0, y0, x1, y1):
    for px, py, t, x, y in _pixels(rows):
        if x0 <= px <= x1 and y0 <= py <= y1 and _get(b, t * 32, x, y) in glyph:
            _put(b, t * 32, x, y, bg)


def order_plates(orig):
    def fn(b):
        for top, word in ((0x24, "AWAY"), (0x28, "HOME")):
            rows = [[top, top + 1], [top + 0x10, top + 0x11], [top + 2, top + 3], [top + 0x12, top + 0x13]]
            _wipe(b, rows, (0xB, 0xC), 9, 2, 2, 13, 29)
            for i, c in enumerate(word):
                _letters(b, rows, c, 0xB, 8 - (_width(c) + 1) // 2, 3 + 7 * i)
        for first, text in ((0xC6, "DH ON"), (0xCC, "NO DH")):
            rows = [[first + d for d in range(6)], [first + 0x10 + d for d in range(6)]]
            _wipe(b, rows, (0xB, 0xC), 9, 6, 2, 41, 12)
            _letters(b, rows, text, 0xB, 24 - (_width(text) + 1) // 2, 5)
    return {SPR_SHEET: [fn]}


DESCRIPTORS.update(SPR_DESC)


def edits(orig):
    """{src: edit fn} (several edits of one block run in order)."""
    fns = {}
    for part in (headers, team_plates, order_plates):
        for src, lst in part(orig).items():
            fns.setdefault(src, []).extend(lst)

    def chain(lst):
        def run(b):
            for f in lst:
                f(b)
        return run
    return {src: chain(lst) for src, lst in fns.items()}
