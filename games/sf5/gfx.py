"""SF5 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf5.py.

edits(orig) -> {source offset of an LZ block: [edit functions]}; the build recompresses each block (in place if it
fits, else to the padded area) and repoints its immediate loaders. Screens' BG maps are 4x4 metatiles (SF2's Meta):
find the index list with tools/metafind.py from a `PROBE=1 tools/debug/sf5_scene.sh` dump.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "sf3"))
import gfxtext
import namefont
from famlz import decompress
from gfxtext import draw, erase
from sf2mod import load

Meta, span = load("gfx").Meta, load("gfx").span   # SF2's metatile map editor
sf4gfx = load("gfx", "sf4")


def sf4_edit(out, fn, sf4_src, src):
    """Run an SF4 edit function (it registers on SF4's block) on SF5's copy of that block at src."""
    tmp = {}
    fn(tmp)
    out.setdefault(src, []).extend(tmp[sf4_src])


# Common BG3 font (LZ $AD:8FA3): same codes as SF4's 0x16B517 (hands 右左両 上横下 $C0.., 投げ, 防, スタミナ $D0-$D7,
# 本 $AA, batter bar 内外野 打ち率, 監督).
GAME_FONT = 0x168FA3
HUD_FONT = 0x1433F6   # in-game HUD font: byte-identical to SF4's 0x146A9D (回表裏 番 本 打点 防)
# Umpire calls (BG3 LZ $A6:B6B9, tiles $100+): pictures laid out as SF4's 0x13BDCA (sf4gfx.UMP_PICS); the フォアボール
# rows (FOUR + BALL) at $84:91E3.. are swapped to read BALL FOUR, as SF4.
UMP_CALLS = 0x1336B9
UMP_FOUR_ROWS = [0x211E3, 0x211EE, 0x211F9]


def ump_templates(orig):
    sf4gfx.UMP_FOUR_ROWS = UMP_FOUR_ROWS
    return sf4gfx.ump_templates(orig)


def tall_mask(text, bold=True):
    """Condensed 12 px caps for narrow labels: the name font (tools/namefont.py) doubled vertically, emboldened 1 px
    right; 1 px between letters, a space is 3 px."""
    rows = [""] * 12
    for i, ch in enumerate(text):
        g = namefont.GLYPHS[ch][:6] if ch != " " else ["."] * 6
        if bold and ch != " ":
            g = ["".join("#" if r[x] == "#" or (x and r[x - 1] == "#") else "." for x in range(len(r))) + r[-1]
                 for r in g]
        for y in range(12):
            rows[y] += ("." if i else "") + g[y // 2]
    return rows


# Main menu (BG1 4bpp): tiles $C0:B000 (block grown to 512 tiles: the game uploads 4 x $1000 bytes anyway),
# defs $CD:90FD, index $B4:C1E2. Header メニュー選択 rows 1-2 cols 10-21 (tiles $01-$18): fill 1, edge 4, bg 3.
# Card labels: rows 12-13 / 24-25, 6 cells each, palette 7: fill 1 on bg 6.
MENU_TILES, MENU_DEFS, MENU_INDEX = 0x203000, 0x2690FD, 0x1A41E2
MENU_LABELS = [((12, 2), "1 GAME"), ((12, 9), "DREAM FA"), ((12, 16), "ALL-STAR"), ((12, 23), "VS OB"),   # 1戦勝負 夢のFA
               ((24, 3), "LEAGUE"), ((24, 10), "MULTI"), ((24, 17), "EDITOR"), ((24, 24), "OPTIONS")]
MENU_POOL = span(0xDF, 0x10E) + span(0x1D0, 0x1FF)


def seq(first, n, attr=0x1C00):
    """A 2-row plate whose top tiles are first.. and bottom tiles follow them (map entries with attr)."""
    return [[attr | t for t in range(first, first + n)], [attr | t for t in range(first + n, first + 2 * n)]]


# Green header plates (BG1 4bpp, palette 7): fill 1, bevel 2/4 on bg 3. (tiles LZ, rect, English)
PLATES = [(0x2065F6, seq(0x01, 12), "MODE SELECT"),   # モード選択 (mode select; the block at 0x272A07 is a copy)
          (0x272A07, seq(0x01, 12), "MODE SELECT"),
          (0x21589E, [[0x1C00 | t for t in span(0x12, 0x1B)], [0x1C00 | t for t in span(0x22, 0x2B)]],
           "TEAM SELECT")]   # チーム選択


def plate(b, rect, text, glyph=(1, 2, 4), bg=3, fill=1, edge=4):
    gfxtext.BPP = 4
    erase(b, 0, rect, glyph=glyph, bg=bg)
    draw(b, 0, rect, text, fill=fill, outline=edge, mask=tall_mask(text))


def plates(out):
    for src, rect, text in PLATES:
        out.setdefault(src, []).append(lambda b, rect=rect, text=text: plate(b, rect, text))


def small_mask(text):
    """The name font's caps (6 rows), 1 px between letters, a space is 2 px."""
    rows = [""] * 6
    for i, ch in enumerate(text):
        g = namefont.GLYPHS[ch][:6]
        for y in range(6):
            rows[y] += ("." if i else "") + g[y]
    return rows


def picture(b, rect, bpp=4):
    """{(x, y): (tile offset, tx, ty)} and the colour grid of a rect of map entries (flips honoured)."""
    gfxtext.BPP = bpp
    where, img = {}, [[0] * (8 * len(rect[0])) for _ in range(8 * len(rect))]
    for px, py, t, x, y in gfxtext._pixels(rect):
        where[px, py] = (t * 8 * bpp, x, y)
        img[py][px] = gfxtext._get(b, t * 8 * bpp, x, y)
    return where, img


def put_picture(b, where, img):
    for (px, py), (off, x, y) in where.items():
        gfxtext._put(b, off, x, y, img[py][px])


# Stadium select (BG1 4bpp LZ $C5:8000): 13 vertical name plates in one 26x6-tile picture (tiles $22-$BD row-major,
# palette 2), plate k = x 16k..16k+15: fill 8 inside x+1..x+13, edge 'a'; text white 1 with shadow 9 (aa 7).
# English runs top to bottom (rotated clockwise) in the small caps: one line, or two when it would pass 45 px.
STAD_TILES = 0x228000
STADIUMS = ["EGG DOME", "JINGU PARK", "MARINE", "TOKORO/ZAWA", "HARBOR/SIDE", "SHACHI/HOKO", "MT. ROKKO",   # as SF4
            "URA-ROKKO", "DEER/COOKIE", "SHAMOJI", "YUMMY DOME", "NAMCO", "AMERICAN"]            # + アメリカン
STAD_HEAD = [[0x2800 | t for t in span(0x01, 0x0A)], [0x2800 | t for t in span(0x0D, 0x16)]]   # 球場選択


def stadium_names(out):
    rect = [[0x2800 | (0x22 + r * 26 + c) for c in range(26)] for r in range(6)]

    def fn(b):
        where, img = picture(b, rect)
        for k, name in enumerate(STADIUMS):
            x0 = 16 * k
            for y in range(47):
                for x in range(x0 + 1, x0 + 14):
                    if img[y][x] in (1, 7, 9):
                        img[y][x] = 8
            lines = name.replace(" ", "/").split("/") if len(small_mask(name)[0]) > 45 else name.split("/")
            masks = [small_mask(s) for s in lines]
            h = sum(len(m) for m in masks) + len(masks) - 1   # text height = plate width used
            assert h <= 13, name
            lx = x0 + (13 - h) // 2 + h                         # rotated clockwise: line 0 at the right
            for m in masks:
                w = len(m[0])
                assert w <= 45, name
                y0 = (47 - w) // 2
                for ty, row in enumerate(m):
                    for tx, p in enumerate(row):
                        if p == "#":
                            x, y = lx - ty, y0 + tx
                            img[y][x] = 1
                            for sx, sy in ((x + 1, y), (x, y + 1), (x + 1, y + 1)):
                                if img[sy][sx] == 8:
                                    img[sy][sx] = 9
                lx -= len(m) + 1
        put_picture(b, where, img)
        plate(b, STAD_HEAD, "STADIUM SELECT", glyph=(1, 5), bg=4, edge=5)   # white, dark green edge on green
    out.setdefault(STAD_TILES, []).append(fn)


def menu(orig, out, metas):
    meta = metas.setdefault(MENU_DEFS, Meta(orig, (MENU_INDEX,), bytearray(decompress(orig, MENU_DEFS)[0])))
    head = seq(0x01, 12)
    pool, rects = list(MENU_POOL), []
    for (row, col), text in MENU_LABELS:
        for r in (row, row + 1):
            for c in range(col, col + 6):
                meta.set(0, r, c, pool.pop(0))
                meta.defs[meta._at(0, r, c) + 1] &= 0x3F   # no flips
        rects.append((meta.rect(0, row, col, row + 1, col + 5), text))

    def fn(b):
        gfxtext.BPP = 4
        b += bytes(0x4000 - len(b))   # tiles $1FD-$1FF
        plate(b, head, "MENU SELECT")
        for rect, text in rects:
            for t in {e & 0x3FF for r in rect for e in r}:
                b[t * 32:t * 32 + 32] = bytes(32)
                for y in range(8):
                    for x in range(8):
                        gfxtext._put(b, t * 32, x, y, 6)
            draw(b, 0, rect, text, fill=1, outline=6, mask=tall_mask(text))
    out.setdefault(MENU_TILES, []).append(fn)


def edits(orig):
    out, metas = {}, {}
    menu(orig, out, metas)
    plates(out)
    stadium_names(out)
    sf4_edit(out, sf4gfx.game_font, sf4gfx.GAME_FONT, GAME_FONT)
    sf4_edit(out, sf4gfx.hud_font, sf4gfx.HUD_FONT, HUD_FONT)
    sf4_edit(out, sf4gfx.ump_calls, sf4gfx.UMP_CALLS, UMP_CALLS)
    for dsrc, meta in metas.items():
        def defs(b, meta=meta):
            b[:] = meta.defs
        out.setdefault(dsrc, []).append(defs)
    return out
