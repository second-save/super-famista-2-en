"""SF4 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf4.py.

edits(orig) -> {source offset of an LZ block: [edit functions]}; the build recompresses each block (in place if it
fits, else to free space) and repoints its immediate loaders (lzcat.sites3, incl. bank $83's `JSR $97E0`).
BG maps of menu-type screens come from the metatile expander `$87:8000` (tools/lua/metalog4.lua): index lists in raw
ROM (8 metatiles per row, 64 per 32x32 screen), 4x4 defs in an LZ block; SF2's Meta edits them.
Workflow per screen: ppudump -> tools/maprows.py -> tools/rectsrc.py DUMP LAYER r0 r1 c0 c1 work/sf4/lzall.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "sf3"))
import gfxtext
from famlz import decompress
from gfxtext import draw, erase
from sf2mod import load

Meta, span = load("gfx").Meta, load("gfx").span   # SF2's metatile map editor


def header(meta, row, c0, c1, pool, clear, s=0):
    """A 2-row header strip of screen s: cols clear on rows row, row+1 -> blank, then c0..c1 get tiles from pool
    row-major. Returns the rect's entries for draw()."""
    tiles = list(pool)
    assert len(tiles) >= 2 * (c1 - c0 + 1), "pool too small"
    for h in (0, 1):
        for c in range(clear[0], clear[1] + 1):
            meta.set(s, row + h, c, tiles.pop(0) if c0 <= c <= c1 else 0)
    return meta.rect(s, row, c0, row + 1, c1)


# Screen headers "Xを選んで下さい" (2 tile rows, glyph + drop shadow on colour 0, 4bpp BG1): the header's tiles are
# re-laid row-major over cols c0..c1 and redrawn.
# (tiles LZ, defs LZ, index lists, row, c0, c1, tile pool, glyph, shadow, cols cleared, English)
HEADERS = [
    # main menu: tiles $91:8000, defs $B0:ADA4, index $B4:EA50 (identity: metatile n at n). Lists $B4:B792/$B812
    # (another screen, drawn right after) reuse metatiles 00-1F of these defs.
    (0x088000, 0x182DA4, (0x1A6A50,), 1, 6, 25, span(0x01, 0x2A), 5, 6, (4, 27), "MENU SELECT"),
]


def headers(orig, out, metas):
    for tsrc, dsrc, idx, row, c0, c1, pool, glyph, shadow, clear, text in HEADERS:
        meta = metas.setdefault(dsrc, Meta(orig, idx, bytearray(decompress(orig, dsrc)[0])))
        rect = header(meta, row, c0, c1, pool, clear)

        def tiles(b, rect=rect, pool=pool, glyph=glyph, shadow=shadow, text=text):
            gfxtext.BPP = 4
            for t in pool:
                erase(b, 0, [[t]], glyph=(glyph, shadow), bg=0)
            draw(b, 0, rect, text, fill=glyph, outline=shadow, shadow=True)
        out.setdefault(tsrc, []).append(tiles)


def cell_tiles(block, top, bot, ch, fill, bg, bpp=4):
    """An 8x16 character cell (Spleen, not bold) in two tiles: fill on bg, ink centred."""
    gfxtext.BPP = bpp
    m = gfxtext.bdf()[ch] if ch != " " else ["."] * 16   # 16 rows, baseline kept
    x0 = max(0, (8 - len(m[0])) // 2)
    for half, t in ((0, top), (8, bot)):
        for y in range(8):
            for x in range(8):
                row = m[half + y] if half + y < len(m) else ""
                ink = 0 <= x - x0 < len(row) and row[x - x0] == "#"
                gfxtext._put(block, t * 8 * bpp, x, y, fill if ink else bg)


# Main menu panel labels (BG1, same tiles/defs/index as the menu header): bars of 8 cols x 2 rows, glyph colour 5 on
# a plain colour-6 bar. Set in character cells: every letter used gets two tiles from the pool of the Japanese
# labels' tiles ($EE-$111, $1C9-$1ED), shared by all labels.
MENU_LABELS = [((12, 2), "ONE GAME"), ((12, 12), "3 GAMES"), ((12, 22), "TRYOUT"),   # 1戦勝負 3戦勝負 入団テスト
               ((24, 2), "LEAGUE"), ((24, 12), "ALL-STAR"), ((24, 22), "OPTIONS")]   # リーグ戦 オールスター オプション


def menu_labels(orig, out, metas):
    meta = metas[0x182DA4]   # made by headers() (menu header)
    pool = span(0xEE, 0x111) + span(0x1C9, 0x1ED)
    letters = sorted({c for _, t in MENU_LABELS for c in t} - {" "})
    assert 2 * len(letters) + 1 <= len(pool)
    tiles = {c: (pool[2 * i], pool[2 * i + 1]) for i, c in enumerate(letters)}
    blank = pool[2 * len(letters)]
    for (row, c0), text in MENU_LABELS:
        assert len(text) <= 8, text
        cells = list(text.center(8))
        for k, ch in enumerate(cells):
            top, bot = tiles[ch] if ch != " " else (blank, blank)
            meta.set(0, row, c0 + k, top)
            meta.set(0, row + 1, c0 + k, bot)

    def fn(b):
        for c, (top, bot) in tiles.items():
            cell_tiles(b, top, bot, c, 5, 6)
        cell_tiles(b, blank, blank, " ", 5, 6)
    out.setdefault(0x088000, []).append(fn)


def edits(orig):
    out, metas = {}, {}
    headers(orig, out, metas)
    menu_labels(orig, out, metas)
    for dsrc, meta in metas.items():
        def defs(b, meta=meta):
            b[:] = meta.defs
        out.setdefault(dsrc, []).append(defs)
    return out
