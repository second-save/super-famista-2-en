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
    # mode select: tiles $92:CE8D (resumable LZ, lzcat.sites4b), defs $B1:D10F, index $B4:B792 (a 2nd list at +$80
    # repeats the header metatiles), header tiles $01-$26 rows 1-2 cols 6-25
    (0x094E8D, 0x18D10F, (0x1A3792,), 1, 6, 24, span(0x01, 0x26), 5, 6, (4, 27), "MODE SELECT"),
    # team select: tiles $98:AFDF, defs $B1:98B2, index $8E:FE75 (identity; $8E:FF75 repeats it), header rows 3-4
    (0x0C2FDF, 0x1898B2, (0x077E75,), 3, 6, 23, span(0x0F, 0x20) + span(0x29, 0x3B), 1, 10, (6, 25), "TEAM SELECT"),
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


# Picture labels: bars of 2 tile rows with a plain background, set in character cells: every letter used gets two
# tiles from the pool (the Japanese labels' tiles), shared by the group's labels.
# (tiles LZ, defs LZ, index lists, pool, fill, bg, [((row, first col, cells), English)])
LABELS = [
    (0x088000, 0x182DA4, (0x1A6A50,), span(0xEE, 0x111) + span(0x1C9, 0x1ED), 5, 6, [   # main menu
        ((12, 2, 8), "ONE GAME"), ((12, 12, 8), "3 GAMES"), ((12, 22, 8), "TRYOUT"),   # 1戦勝負 3戦勝負 入団テスト
        ((24, 2, 8), "LEAGUE"), ((24, 12, 8), "ALL-STAR"), ((24, 22, 8), "OPTIONS")]),  # リーグ戦 オールスター オプション
    (0x094E8D, 0x18D10F, (0x1A3792,), span(0x168, 0x17E), 5, 6, [                        # mode select
        ((24, 10, 12), "ROOKIE LIST")]),                                                   # 新入団選手一覧
]


def labels(orig, out, metas):
    for tsrc, dsrc, idx, pool, fill, bg, items in LABELS:
        meta = metas.setdefault(dsrc, Meta(orig, idx, bytearray(decompress(orig, dsrc)[0])))
        letters = sorted({c for _, t in items for c in t} - {" "})
        assert 2 * len(letters) + 1 <= len(pool), f"{tsrc:#x}: pool too small"
        tiles = {c: (pool[2 * i], pool[2 * i + 1]) for i, c in enumerate(letters)}
        blank = pool[2 * len(letters)]
        for (row, c0, n), text in items:
            assert len(text) <= n, text
            for k, ch in enumerate(text.center(n)):
                top, bot = tiles[ch] if ch != " " else (blank, blank)
                meta.set(0, row, c0 + k, top)
                meta.set(0, row + 1, c0 + k, bot)

        def fn(b, tiles=tiles, blank=blank, fill=fill, bg=bg):
            for c, (top, bot) in tiles.items():
                cell_tiles(b, top, bot, c, fill, bg)
            cell_tiles(b, blank, blank, " ", fill, bg)
        out.setdefault(tsrc, []).append(fn)


# Team name plates under the team select mascot (BG3 2bpp LZ $A0:A634, team k = tiles 12k.. (6 top, 6 bottom),
# 48x16). Each plate keeps its own colours: outline = the colour touching the background most, fill = the other.
TEAM_PLATES = 0x102634
TEAM_NAMES = ["ALL/CENTRAL", "ALL/PACIFIC", "DRAGONS", "CARP", "SWALLOWS", "BUFFALOES", "GIANTS", "BAYSTARS",
              "LIONS", "BLUE WAVE", "MARINES", "FIGHTERS", "TIGERS", "HAWKS", "NAMCO/STARS", "DREAMS",
              "ALL/EAST", "ALL/WEST"]


def plate_colours(b, k):
    from collections import Counter
    px = [[0] * 48 for _ in range(16)]
    for h in (0, 1):
        for c in range(6):
            o = (12 * k + h * 6 + c) * 16
            for y in range(8):
                for x in range(8):
                    px[h * 8 + y][c * 8 + x] = (b[o + 2 * y] >> (7 - x) & 1) | (b[o + 2 * y + 1] >> (7 - x) & 1) << 1
    edge, all_ = Counter(), Counter()
    for y in range(16):
        for x in range(48):
            v = px[y][x]
            if v:
                all_[v] += 1
                if any(0 <= y + j < 16 and 0 <= x + i < 48 and px[y + j][x + i] == 0 for j in (-1, 0, 1) for i in (-1, 0, 1)):
                    edge[v] += 1
    outline = max(edge, key=lambda v: edge[v] / all_[v])
    fill = max((v for v in all_ if v != outline), key=all_.get, default=3 if outline != 3 else 2)
    return fill, outline


def team_plates(out):
    caption_px = load("gfx").caption_px

    def fn(b):
        for k, text in enumerate(TEAM_NAMES):
            fill, outline = plate_colours(b, k)
            px = caption_px(text)
            for h in (0, 1):
                for c in range(6):
                    o = (12 * k + h * 6 + c) * 16
                    for y in range(8):
                        row = [{0: 0, 1: outline, 3: fill}[v] for v in px[h * 8 + y][c * 8:c * 8 + 8]]
                        b[o + 2 * y] = sum((v & 1) << (7 - x) for x, v in enumerate(row))
                        b[o + 2 * y + 1] = sum((v >> 1) << (7 - x) for x, v in enumerate(row))
    out.setdefault(TEAM_PLATES, []).append(fn)


def edits(orig):
    out, metas = {}, {}
    headers(orig, out, metas)
    labels(orig, out, metas)
    team_plates(out)
    for dsrc, meta in metas.items():
        def defs(b, meta=meta):
            b[:] = meta.defs
        out.setdefault(dsrc, []).append(defs)
    return out
