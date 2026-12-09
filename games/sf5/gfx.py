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


def tall_mask(text, bold=True, gap=1):
    """Condensed 12 px caps for narrow labels: the name font (tools/namefont.py) doubled vertically, emboldened 1 px
    right; gap px between letters, a space is 3 px."""
    rows = [""] * 12
    for i, ch in enumerate(text):
        g = namefont.GLYPHS[ch][:6] if ch != " " else ["."] * 6
        if bold and ch != " ":
            g = ["".join("#" if r[x] == "#" or (x and r[x - 1] == "#" and r[x + 1:x + 2] != "#") else "."
                         for x in range(len(r))) + r[-1] for r in g]   # a 1 px gap (H, N, M) stays open
        for y in range(12):
            rows[y] += ("." * gap if i else "") + g[y // 2]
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


# Stadium pictures (OBJ 4bpp, 13 LZ blocks listed at $89:D962, 3-byte pointers): each bakes its capacity box
# "NNNNN人"; 人 (sprite tiles $C6 over $D6, rows 2-10 of the 16) becomes a little person pictogram.
STAD_PICS = 0x4D962
PEOPLE = ["333ff333", "33ffff33", "333ff333", "3ffffff3", "f3ffff3f", "33ffff33", "33f33f33", "33f33f33", "3ff33ff3"]
HITO = ["333ff333", "333ff333", "333ff333", "33ffff33", "33ffff33", "3ffffff3", "3ff33ff3", "fff33fff", "ff3333ff"]


def stadium_people(orig, out):
    def fn(b):
        gfxtext.BPP = 4
        for y, (old, new) in enumerate(zip(HITO, PEOPLE), 2):
            off = (0xC6 if y < 8 else 0xD6) * 32
            assert all(gfxtext._get(b, off, x, y % 8) == int(c, 16) for x, c in enumerate(old)), "人 moved"
            for x, c in enumerate(new):
                gfxtext._put(b, off, x, y % 8, int(c, 16))
    for k in range(13):
        p = STAD_PICS + 3 * k
        a = int.from_bytes(orig[p:p + 3], "little")
        src = (a >> 16 & 0x7F) << 15 | a & 0x7FFF
        out.setdefault(src, []).append(fn)
        LZ_EXTRA[src] = [(p + 2, p)]   # table pointer to repoint if the block moves


LZ_EXTRA = {}   # src -> [(bank operand, address operand)] for relocate()


# Stadium names in kanji for the game intro (BG3 2bpp, ink 1 on 0): two copies of a sheet, LZ 0x18A444 (160 tiles)
# and 0x26D60D (156); stadium k (STADIUMS order) = tiles 12k..12k+5 over 12k+6..12k+11 (48x16).
STAD_KANJI = (0x18A444, 0x26D60D)


# Kobe stand banner がんばろう神戸 (BG2 4bpp LZ 0x09B3EE, loaded at tile $20; pointer in a stadium record at
# 0x471D3): VRAM tiles $83-$8F over $9F-$AB, background 1, each kana in its own colour (a 9 8 7 6 5) with an 'e'
# outline right/below. English in the bold condensed caps, the colours cycling per word.
KOBE, KOBE_PTR = 0x09B3EE, 0x471D3
KOBE_TEXT, KOBE_COLOURS = "HANG IN THERE, KOBE", (0xA, 0x9, 0x8, 0x7, 0x6, 0x5)


def kobe_banner(out):
    rect = [[t - 0x20 for t in range(0x83, 0x90)], [t - 0x20 for t in range(0x9F, 0xAC)]]

    def fn(b):
        where, img = picture(b, rect)
        for y in range(15):
            for x in range(len(img[0])):
                if 1 <= y < 14:
                    img[y][x] = 1
                elif img[y][x] not in (2, 3):   # the kana poke into the frame rows 0 and 14
                    img[y][x] = 2
        m = tall_mask(KOBE_TEXT, bold=False, gap=2)   # bold letters would merge through the outline
        assert len(m[0]) <= len(img[0]) - 4, len(m[0])
        x0 = (len(img[0]) - len(m[0])) // 2
        gaps = _gaps([x for x in range(len(m[0])) if all(r[x] == "." for r in m)])   # word spaces
        ink = {(x0 + x, 1 + y): KOBE_COLOURS[sum(s < x for s in gaps) % len(KOBE_COLOURS)]
               for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
        for (x, y), c in ink.items():
            for sx, sy in ((x + 1, y), (x, y + 1), (x + 1, y + 1)):
                if (sx, sy) not in ink and sy < 14:
                    img[sy][sx] = 0xE
        for (x, y), c in ink.items():
            img[y][x] = c
        put_picture(b, where, img)
    out.setdefault(KOBE, []).append(fn)
    LZ_EXTRA[KOBE] = [(KOBE_PTR + 2, KOBE_PTR)]


def _gaps(spaces):
    """Start columns of runs of >= 3 blank columns (word spaces) in a mask."""
    runs, prev, start = [], None, None
    for x in spaces + [None]:
        if x is not None and prev is not None and x == prev + 1:
            prev = x
            continue
        if start is not None and prev - start >= 2:
            runs.append(start)
        start = prev = x
    return runs


# Title logo (tools/make_logo_sf5.py -> logo.bin): ファミスタ = BG1 LZ 0x24E45C, every logo cell its own tile
# (map rows 2-10 below, tile $01 = (R) kept); スーパー = OBJ LZ 0x24F007 (tile 0 = OBJ tile 0): 32x32 sprites 0, 4,
# 8, $C at screen y 8, 16x16 sprites $40-$4E at y 40, x from 32.
TITLE_BG, TITLE_OBJ = 0x24E45C, 0x24F007
TITLE_ROWS = {3: (18, 0x02, 5), 4: (14, 0x07, 9), 5: (10, 0x10, 13), 6: (5, 0x1D, 18), 7: (5, 0x2F, 17),
              8: (4, 0x40, 18), 9: (4, 0x52, 17), 10: (9, 0x63, 12)}   # row: (first col, first tile, cells)


def title_logo(out):
    data = (Path(__file__).parent / "logo.bin").read_bytes()
    bg, obj = data[:192 * 72], data[192 * 72:]

    def bgfn(b):
        gfxtext.BPP = 4
        for r, (c0, t0, n) in TITLE_ROWS.items():
            for k in range(n):
                for y in range(8):
                    for x in range(8):
                        gfxtext._put(b, (t0 + k) * 32, x, y, bg[((r - 2) * 8 + y) * 192 + (c0 + k) * 8 + x])

    def objfn(b):
        gfxtext.BPP = 4
        sprites = [(4 * k, 32 * k, 0, 32) for k in range(4)] + [(0x40 + 2 * k, 16 * k, 32, 16) for k in range(8)]
        for t, sx, sy, size in sprites:
            for Y in range(size):
                for X in range(size):
                    tile = t + X // 8 + 16 * (Y // 8)
                    gfxtext._put(b, tile * 32, X % 8, Y % 8, obj[(sy + Y) * 128 + sx + X])
    out.setdefault(TITLE_BG, []).append(bgfn)
    out.setdefault(TITLE_OBJ, []).append(objfn)


# Small logo of the game intro (OBJ LZ 0x143C7C loaded at OBJ tile $60; 16x16 sprites $C8 $CA $CC $CE $E0 over
# $E2..$EA, screen 80x32, palette 2): スーパー in yellows 7-9 outlined a, ファミスタ red e outlined navy b, then a
# yellow 5 (x >= 63, kept).
MINI_LOGO, MINI_W = 0x143C7C, 63
MINI_SPRITES = [[0xC8, 0xCA, 0xCC, 0xCE, 0xE0], [0xE2, 0xE4, 0xE6, 0xE8, 0xEA]]


def mini_logo(out):
    def at(x, y):
        t = MINI_SPRITES[y // 16][x // 16] - 0x60 + (x % 16) // 8 + 16 * ((y % 16) // 8)
        return t * 32, x % 8, y % 8

    def fn(b):
        gfxtext.BPP = 4
        layer = {}
        for text, y0, face, edge in (("SUPER", 3, (7, 8, 9), 0xA), ("FAMISTA", 18, (0xE,), 0xB)):
            m = tall_mask(text)
            x0 = MINI_W - 2 - len(m[0])   # right-aligned against the 5
            ink = {(x0 + x, y0 + y): face[y * len(face) // len(m)]
                   for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
            for x, y in ink:
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        if (x + dx, y + dy) not in ink and 0 <= x + dx < MINI_W:
                            layer[x + dx, y + dy] = edge
            layer.update(ink)
        for y in range(32):
            for x in range(MINI_W):
                gfxtext._put(b, *at(x, y), layer.get((x, y), 0))
    out.setdefault(MINI_LOGO, []).append(fn)


# League menu (BG1 4bpp tiles LZ 0x0A0000, defs LZ 0x187AE6, index 0x1A5062; bubbles fill 'a', ink 4 with shadow
# f right/below): つづきから / [130]試合 / [0]試合消化 (BG3), ペナントレース / はじめから, リーグ戦 / はじめから (the
# two はじめから share tiles $91-$96 / $9B-$9F; their last cells $A0 / $A4 hold the glove picture's edge). $73 is the
# shared bubble fill. CONTINUE and SEASON leave cells empty: their tiles $78 $7F $85 $86 go to LEAGUE's blank cell
# and to a 4th GAMES cell. BG3 試合消化 = LZ 0x18D684 tiles $20-$25 over $30-$35 (ink 1 outlined 3).
LEAGUE_TILES, LEAGUE_DEFS, LEAGUE_INDEX = 0x0A0000, 0x187AE6, 0x1A5062
LEAGUE_MOVES = [((7, 3), 0x73), ((7, 10), 0x73), ((7, 19), 0x73), ((7, 20), 0x73),
                ((6, 26), 0x85), ((8, 10), 0x86), ((9, 10), 0x78)]
LEAGUE_ITEMS = [((6, 3, 10), "CONTINUE", True), ((6, 15, 18), "SEASON", False), ((6, 25, 28), "LEAGUE", False),
                ((8, 15, 19), "NEW", True), ((8, 24, 28), "NEW", True), ((8, 7, 10), "GAMES", True)]
LEAGUE_ERASE = [(6, 7, 3, 10), (6, 7, 15, 20), (7, 7, 14, 14), (7, 7, 21, 21), (6, 7, 25, 28), (8, 9, 15, 20), (8, 9, 24, 29),
                (8, 9, 7, 9)]   # JP glyph rects (rows, cols)
LEAGUE_BG3 = 0x18D684


def league_menu(orig, out, metas):
    meta = metas.setdefault(LEAGUE_DEFS, Meta(orig, (LEAGUE_INDEX,), bytearray(decompress(orig, LEAGUE_DEFS)[0])))
    old = {r: meta.rect(0, r[0], r[2], r[1], r[3]) for r in LEAGUE_ERASE}
    for (r, c), t in LEAGUE_MOVES:
        meta.set(0, r, c, t)
    new = [(meta.rect(0, r, c0, r + 1, c1), text, bold) for (r, c0, c1), text, bold in LEAGUE_ITEMS]

    def fn(b):
        gfxtext.BPP = 4
        for rect in old.values():   # erase the Japanese (ink 4, shadow f) on the old tiles
            where, img = picture(b, rect)
            for (x, y), (off, _, _) in where.items():
                pic = off in (0xA0 * 32, 0xA4 * 32) and y >= 15   # the glove's edge
                if img[y][x] in (4, 0xF) and off != 0x73 * 32 and not pic:
                    img[y][x] = 0xA
            put_picture(b, {k: v for k, v in where.items() if v[0] != 0x73 * 32}, img)
        for rect, text, bold in new:
            where, img = picture(b, rect)
            m = tall_mask(text, bold=bold)
            x0 = (len(img[0]) - len(m[0])) // 2 if text != "GAMES" else len(img[0]) - len(m[0])   # after "130"
            ink = {(x0 + x, 2 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
            for x, y in ink:
                for sx, sy in ((x + 1, y), (x, y + 1), (x + 1, y + 1)):
                    if (sx, sy) not in ink and sx < len(img[0]) and img[sy][sx] == 0xA:
                        img[sy][sx] = 0xF
                img[y][x] = 4
            assert all(where[k][0] != 0x73 * 32 for k in ink), text
            put_picture(b, {k: v for k, v in where.items() if v[0] != 0x73 * 32}, img)
    out.setdefault(LEAGUE_TILES, []).append(fn)

    def bg3(b):
        gfxtext.BPP = 2
        m = tall_mask("PLAYED")
        x0 = (48 - len(m[0])) // 2
        ink = {(x0 + x, 2 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
        for y in range(16):
            for x in range(48):
                t = 0x20 + x // 8 + 16 * (y // 8)
                near = any((x + dx, y + dy) in ink for dx in (-1, 0, 1) for dy in (-1, 0, 1))
                gfxtext._put(b, t * 16, x % 8, y % 8, 1 if (x, y) in ink else 3 if near else 0)
    out.setdefault(LEAGUE_BG3, []).append(bg3)


# League standings header 試 勝 敗 勝率 差 (BG1 4bpp tiles LZ 0x0DAEA5, defs LZ 0x16F7FB shared by the league
# screens' indexes $B2:B09A..$B2:B29A, this one 0x19311A; map rows 6-7, ink d with shadow 1 on 0). 勝率 reuses 勝's
# tiles: its cells become blank, 率 $81 $82 / $8E $8F, centred on cols 23-24 for PCT.
STAND_TILES, STAND_DEFS = 0x0DAEA5, 0x16F7FB
STAND_INDEX = (0x19309A, 0x19311A, 0x19319A, 0x19321A, 0x19329A)
STAND_HEAD = [((0x7A, 0x7B), "G"), ((0x7D, 0x7E), "W"), ((0x7F, 0x80), "L"), ((0x81, 0x82), "PCT"),
              ((0x83, 0x84), "GB")]   # top tiles; bottoms are +$0D
STAND_MOVES = [((6, 22), 0), ((7, 22), 0), ((6, 25), 0), ((7, 25), 0),
               ((6, 23), 0x81), ((7, 23), 0x8E), ((6, 24), 0x82), ((7, 24), 0x8F)]


def paint(b, rect, m, ink, shadow, bg, x0=None, y0=2, keep=lambda x, y: False, bpp=4):
    """Redraw a rect of map words: mask m at (x0 centred, y0) in ink, shadow right/below, the rest bg (unless
    keep(x, y))."""
    where, img = picture(b, rect, bpp)
    w = len(img[0])
    x0 = (w - len(m[0])) // 2 if x0 is None else x0
    ink_px = {(x0 + x, y0 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
    for y in range(len(img)):
        for x in range(w):
            if keep(x, y):
                continue
            img[y][x] = (ink if (x, y) in ink_px else
                         shadow if {(x - 1, y), (x, y - 1), (x - 1, y - 1)} & ink_px else bg)
    put_picture(b, where, img)


# Team stats header 得 失 打率 防率 本 盗 (index 0x19321A, screen 3 of STAND_INDEX): 率 is the standings' PCT tiles:
# blanked, 打 and 防 moved to the middle of their columns. Schedule (index 0x19329A, screen 4): title [4]月の日程 ->
# [4]TH MONTH (BG3 digit; the season runs April-October) on $D1-$D6 / $DB-$E0, legend *=ビジター (row 26, cols
# 22-29, tiles $126-$12D) -> *=AWAY.
TEAM_MOVES = [((6, 14), 0), ((7, 14), 0), ((6, 17), 0), ((7, 17), 0), ((6, 15), 0xB9), ((6, 16), 0xBA),
              ((7, 15), 0xC5), ((7, 16), 0xC6), ((6, 19), 0), ((7, 19), 0), ((6, 22), 0), ((7, 22), 0),
              ((6, 20), 0xBB), ((6, 21), 0xBC), ((7, 20), 0xC7), ((7, 21), 0xC8)]
TEAM_HEAD = [(0xB5, "R"), (0xB7, "RA"), (0xB9, "AVG"), (0xBB, "ERA"), (0xBD, "HR"), (0xBF, "SB")]   # bottoms +$0C
SCHED_MOVES = [((2, 11), 0), ((2, 12), 0), ((2, 13), 0), ((3, 11), 0), ((3, 12), 0), ((3, 13), 0)]


def team_stats(orig, out, metas):
    meta = metas[STAND_DEFS]
    for (r, c), t in TEAM_MOVES:
        meta.set(3, r, c, t)
    for (r, c), t in SCHED_MOVES:
        meta.set(4, r, c, t)
    title = meta.rect(4, 2, 5, 3, 10)
    legend = meta.rect(4, 26, 22, 26, 29)
    legend_old = [[0x0926]]

    def fn(b):
        gfxtext.BPP = 4
        for t, text in TEAM_HEAD:
            paint(b, [[0x0800 | t, 0x0800 | t + 1], [0x0800 | t + 0x0C, 0x0800 | t + 0x0D]],
                  tall_mask(text, bold=len(text) < 3), 0xD, 1, 0)
        paint(b, title, tall_mask("TH MONTH"), 0xD, 1, 0, x0=1)
        star = picture(b, legend_old)[1]   # the '*' (x 0-7) is kept
        away = ["." * len(small_mask("AWAY")[0])] + small_mask("AWAY") + ["." * len(small_mask("AWAY")[0])]
        equals = ["......", "......", "######", "......", "######", "......", "......", "......"]
        m = ["".join("#" if v == 0xD else "." for v in star[y][:8]) + ".." + equals[y] + ".." + away[y]
             for y in range(8)]
        paint(b, legend, m, 0xD, 0xF, 0, x0=0, y0=0)
    out.setdefault(STAND_TILES, []).append(fn)


# League player stats (batters 打率 本 点 盗, pitchers 防 試 勝 負 S): BG1 4bpp LZ 0x1355E0 (block tile = VRAM tile),
# header rows 4-5 read off the screens. BG3 2bpp (ink 1, shadow 3): 規定打数 / 規定投球回数 LZ 0x137463 (= BG3 tiles
# $200+), チーム内合計 and the pitcher roles 先 / リ in the league font LZ 0x134141 (= BG3 tiles 0+).
PLAYER_TILES, PLAYER_KEYS, LEAGUE_FONT = 0x1355E0, 0x137463, 0x134141
# Defs LZ 0x192B2E: 打率 (def 8, 4 cells) shares 打 $09 $0A / $18 $19 with the top-30 hits page's 打 (= at bats,
# def $26), so def 8 shows AVG on its middle two cells ($0B $0C) and the 打 tiles become AB. Hits page: 安 二 三.
PLAYER_DEFS = 0x192B2E
PLAYER_DEF_AVG = (8, [0x0800, 0x080B, 0x080C, 0x0800, 0x0800, 0x081A, 0x081B, 0x0800])   # its rows 0-1
PLAYER_HEAD = [((0x0B, 0x0C), (0x1A, 0x1B), "AVG", 0xF), ((0x09, 0x0A), (0x18, 0x19), "AB", 0xF),
               ((0x2E, 0x2F), (0x35, 0x36), "H", 0xF), ((0x31, 0x32), (0x37, 0x38), "2B", 0xF),
               ((0x33, 0x34), (0x39, 0x3A), "3B", 0xF), ((0x0E, 0x0F), (0x1D, 0x1E), "HR", 0xF),
               ((0x10, 0x11), (0x1F, 0x20), "RBI", 0xF), ((0x12, 0x13), (0x21, 0x22), "SB", 0xF),
               ((0x3B, 0x3C), (0x45, 0x46), "ERA", 1), ((0x3D, 0x3E), (0x47, 0x48), "G", 1),
               ((0x3F, 0x40), (0x49, 0x4A), "W", 1), ((0x41, 0x42), (0x4B, 0x4C), "L", 1),
               ((0x43, 0x44), (0x4D, 0x4E), "SV", 1),
               ((0x4F, 0x50, 0x51, 0x52), (0x57, 0x58, 0x59, 0x5A), "CG", 1),   # top-30 pitchers page 2: 完投 回 振
               ((0x53, 0x54), (0x5B, 0x5C), "IP", 1), ((0x55, 0x56), (0x5D, 0x5E), "SO", 1)]
PLAYER_KEY_TEXT = [(range(0xC0, 0xC5), "MIN. AB"), (range(0xCA, 0xD1), "MIN. IP")]   # bottoms +5 / +7
TOP30_TITLES = [(0x5C, "TOP HITTERS"), (0x80, "TOP PITCHERS")]   # 打撃30傑 / 投手30傑
PLAYER_FONT_TEXT = [(range(0xD0, 0xD7), 7, "TEAM TOTAL"), (range(0xA8, 0xA9), 1, "SP"), (range(0xAA, 0xAB), 1, "RP")]


def player_stats(out):
    def defs(b):
        k, words = PLAYER_DEF_AVG
        assert b[k * 32:k * 32 + 2] == b"\x09\x08"
        b[k * 32:k * 32 + 16] = b"".join(w.to_bytes(2, "little") for w in words)

    def tiles(b):
        b[0x30 * 32:0x31 * 32] = bytes(32)   # 安's third top cell
        for top, bot, text, shadow in PLAYER_HEAD:
            m = tall_mask(text, bold=(len(text) < 3 or len(top) > 2) and "H" not in text)   # bold H is a block
            paint(b, [[0x0800 | t for t in top], [0x0800 | t for t in bot]], m, 0xD, shadow, 0)

    def keys(b):
        for top, text in PLAYER_KEY_TEXT:
            paint(b, [list(top), [t + len(top) for t in top]], tall_mask(text), 1, 3, 0, x0=0, bpp=2)

    def font(b):
        for top, n, text in PLAYER_FONT_TEXT:
            rect = [list(top), [t + n for t in top]]
            if len(text) == 2:   # 8 px cell: the two small caps without a gap
                m = ["".join(r) for r in zip(*map(small_mask, text))]
                paint(b, rect, m, 1, 3, 0, x0=0, y0=5, bpp=2)
            else:
                paint(b, rect, tall_mask(text), 1, 3, 0, bpp=2)
        for first, text in TOP30_TITLES:   # 8 cells, top tile even, bottom = top + 1
            rect = [list(range(first, first + 16, 2)), list(range(first + 1, first + 16, 2))]
            paint(b, rect, tall_mask(text, bold=False), 1, 3, 0, bpp=2)   # bold H is a block
    out.setdefault(PLAYER_TILES, []).append(tiles)
    out.setdefault(PLAYER_DEFS, []).append(defs)
    out.setdefault(PLAYER_KEYS, []).append(keys)
    out.setdefault(LEAGUE_FONT, []).append(font)


# League team picker header 参加チームを選んで下さい (BG1 4bpp LZ 0x0E565A = VRAM tile, palette 3, ink 5 / shadow a):
# map rows 3-4 cols 4-27 from defs LZ 0x191590 (row 3 = defs 1-6 row 3, row 4 = defs 8-13 row 0). Row 3 has shared
# blank cells at cols 10, 11, 13: cols 4-5 become blank and their tiles $01 $02 / $16 fill those cells.
PICK_LG_DEFS, PICK_LG_TILES = 0x191590, 0x0E565A
PICK_LG_SET = [(1, 3, [0, 0, 3, 4]), (2, 3, [5, 6, 1, 2]), (3, 3, [7, 0x16, 8, 9]), (8, 0, [0, 0, 0x18, 0x19])]
PICK_LG_RECT = [[3, 4, 5, 6, 1, 2, 7, 0x16, 8, 9] + list(range(0x0A, 0x16)), list(range(0x18, 0x2E))]   # cols 6-27


def league_pick(out):
    def defs(b):
        for k, r, tiles in PICK_LG_SET:
            for c, t in enumerate(tiles):
                b[k * 32 + 8 * r + 2 * c:k * 32 + 8 * r + 2 * c + 2] = (0x0C00 | t).to_bytes(2, "little")

    def tiles(b):
        m = tall_mask("CHOOSE THE LEAGUE TEAMS")
        paint(b, [[0x0C00 | t for t in row] for row in PICK_LG_RECT], m, 5, 0xA, 0, x0=80 - len(m[0]) // 2)
    out.setdefault(PICK_LG_DEFS, []).append(defs)
    out.setdefault(PICK_LG_TILES, []).append(tiles)


# League pre-game card (BG3 2bpp sheet LZ 0x14F876 = BG3 tiles $100+, ink 1 / shadow 3; byte strings in bank $85,
# $EE = $2100). Date 4月 5日(金): digits by code, 月 / 日 markers -> "/" and blanks ($183 / $187 are blank), the
# weekday table $85:D678 (glyph = t t+1 / t+2 t+3) keeps its tiles, redrawn SUN..SAT. 現在1位 -> RANK 1, 勝 -> W,
# 先攻 / 後攻 (shared 攻) -> AWAY / HOME on three cells each.
CARD_SHEET = 0x14F876
CARD_STRINGS = {0x2D686: "88 83 20 20 83 83 b0 20 20 b2", 0x2D691: "8a 87 20 20 87 87 b1 20 20 b3",
                0x2D7AF: "80 81 82 83 83 83", 0x2D7B6: "84 85 86 87 87 87",
                0x2D889: "90 91 92 83", 0x2D88E: "93 94 95 87", 0x2D893: "96 97 98 83", 0x2D898: "99 9a 9b 87"}
CARD_OLD = {0x2D686: "78 79 20 20 7c 7d b0 20 20 b2", 0x2D691: "7a 7b 20 20 7e 7f b1 20 20 b3",
            0x2D7AF: "80 81 82 83 88 89", 0x2D7B6: "84 85 86 87 8a 8b",
            0x2D889: "90 91 98 99", 0x2D88E: "92 93 9a 9b", 0x2D893: "94 95 98 99", 0x2D898: "96 97 9a 9b"}
CARD_TEXT = [([[0x88], [0x8A]], "/", 0), ([[0x80, 0x81, 0x82], [0x84, 0x85, 0x86]], "RANK", None),
             ([[0x8C, 0x8D], [0x8E, 0x8F]], "W", 1), ([[0x90, 0x91, 0x92], [0x93, 0x94, 0x95]], "AWAY", None),
             ([[0x96, 0x97, 0x98], [0x99, 0x9A, 0x9B]], "HOME", None)]
WEEKDAYS = [(0x7C, "SUN"), (0x78, "MON"), (0x9C, "TUE"), (0xA0, "WED"), (0xA4, "THU"), (0xA8, "FRI"), (0xAC, "SAT")]


# Team-select sprite tags (OBJ 4bpp LZ $CB:9246 = 0x259246, 16x16 sprite t = t t+1 / t+$10 t+$11): 先 攻 / 後 攻
# squares (shown stacked) -> AW AY / HO ME, the 有 / 無 of DH有 / DH無 -> ON / OFF (the drawn DH kept), 夢の -> DREAM,
# がんばれ! ($4C $4E $6E) -> GO GO!. (sprites, inner box x0 x1 y0 y1, text, ink, shadow, fill)
TAGS = 0x259246
TAG_TEXT = [([0x08, 0x0A], (3, 12, 3, 28), "AW/AY", 0xB, 0xC, 9),   # 先 over 攻: one 16x32 plate
            ([0x0C, 0x0E], (3, 12, 3, 28), "HO/ME", 0xB, 0xC, 9),
            ([0x20, 0x22, 0x24], (31, 44, 3, 12), "ON", 0xB, 0xC, 9),
            ([0x26, 0x28, 0x2A], (31, 44, 3, 12), "OFF", 0xB, 0xC, 9),
            ([0x68, 0x6A], (3, 28, 2, 13), "DREAM", 8, 0xD, 0xD),
            ([0x4C, 0x4E, 0x6E], (3, 44, 2, 13), "GO GO!", 8, 0xD, 0xD)]


def team_tags(out):
    def fn(b):
        for tops, (x0, x1, y0, y1), text, ink, shadow, fill in TAG_TEXT:
            if "/" in text:   # stacked squares: two 12 px lines
                rect = [[t + r + d for d in (0, 1)] for t in tops for r in (0, 0x10)]
                a, c = (tall_mask(s, bold=False) for s in text.split("/"))
                w = max(len(a[0]), len(c[0]))
                m = [r.center(w, ".") for r in a] + ["." * w] * 2 + [r.center(w, ".") for r in c]
            else:
                rect = [[t + d for t in tops for d in (0, 1)], [t + 0x10 + d for t in tops for d in (0, 1)]]
                m = small_mask(text)
            assert len(m[0]) <= x1 - x0 + 1, text
            paint(b, rect, m, ink, shadow, fill, x0=x0 + (x1 - x0 + 1 - len(m[0])) // 2,
                  y0=y0 + (y1 - y0 + 1 - len(m)) // 2,
                  keep=lambda x, y, box=(x0, x1, y0, y1): not (box[0] <= x <= box[1] and box[2] <= y <= box[3]))
    out.setdefault(TAGS, []).append(fn)


# Pre-game badges (OBJ LZ 0x0BE000, block tile = OBJ tile - $80 there): 80x32, five 16x16 sprites a row (tile t: t t+1
# / t+$10 t+$11, second row +$20). Text ink a, shadow c on the green f / e; the rim's 2-c bulbs stay. 日本シリーズ第N戦
# keeps x 32-47 of line 2 free for the game-number sprite.
BADGES = 0x0BE000
BADGE_TEXT = [([0x00, 0x02, 0x04, 0x06, 0x08], ("OPENING", None), ("DAY", None)),           # ペナントレース開幕
              ([0x8E, 0xC0, 0xC2, 0xC4, 0xC6], ("JAPAN SERIES", None), ("GAME", 30)),      # 日本シリーズ第 戦
              ([0x100, 0x102, 0x104, 0x106, 0x108], ("ALL-STAR", None), ("GAME", None))]   # オールスター戦


def badges(out):
    def fn(b):
        gfxtext.BPP = 4
        for tops, *lines in BADGE_TEXT:
            rect = [[t + dy + dx for t in tops for dx in (0, 1)] for dy in (0, 0x10, 0x20, 0x30)]
            where, img = picture(b, rect)
            text_px = (0xA, 0xC, 2)   # the kana strokes (also over the d / e rim)
            for _ in range(3):        # fill from the surrounding background, outside in
                old = [row[:] for row in img]
                for y in range(32):
                    for x in range(80):
                        if old[y][x] in text_px:
                            near = [old[y + j][x + i] for j in (-1, 0, 1) for i in (-1, 0, 1)
                                    if 0 <= y + j < 32 and 0 <= x + i < 80 and old[y + j][x + i] not in text_px]
                            if near:
                                img[y][x] = max(set(near), key=near.count)
            for (text, right), y0 in zip(lines, (4, 16)):
                m = tall_mask(text, bold=False)
                w = len(m[0])
                x0 = (80 - w) // 2 if right is None else right - w
                ink = {(x0 + x, y0 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
                for x, y in ink:
                    img[y][x] = 0xA
                for x, y in ink:
                    for p in ((x + 1, y), (x, y + 1), (x + 1, y + 1)):
                        if p not in ink:
                            img[p[1]][p[0]] = 0xC
            put_picture(b, where, img)
    out.setdefault(BADGES, []).append(fn)


def card_strings(orig):
    """Raw ROM edits: the card's byte strings (same lengths)."""
    out = {}
    for at, new in CARD_STRINGS.items():
        old = bytes.fromhex(CARD_OLD[at])
        assert orig[at] == len(old) and orig[at + 1:at + 1 + len(old)] == old, hex(at)
        out[at + 1] = bytes.fromhex(new)
    return out


def card(out):
    def fn(b):
        for rect, text, x0 in CARD_TEXT:
            paint(b, rect, tall_mask(text, bold=text == "/"), 1, 3, 0, x0=x0, bpp=2)   # bold W reads as N
        for t, text in WEEKDAYS:
            paint(b, [[t, t + 1], [t + 2, t + 3]], tall_mask(text, bold=False), 1, 3, 0, bpp=2)
    out.setdefault(CARD_SHEET, []).append(fn)


def standings(orig, out, metas):
    meta = metas.setdefault(STAND_DEFS, Meta(orig, STAND_INDEX, bytearray(decompress(orig, STAND_DEFS)[0])))
    for (r, c), t in STAND_MOVES:
        meta.set(1, r, c, t)

    def fn(b):
        gfxtext.BPP = 4
        for (l, r), text in STAND_HEAD:
            rect = [[0x0800 | l, 0x0800 | r], [0x0800 | (l + 0x0D), 0x0800 | (r + 0x0D)]]
            where, img = picture(b, rect)
            m = tall_mask(text, bold=len(text) < 3)
            x0 = (16 - len(m[0])) // 2
            ink = {(x0 + x, 2 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
            for y in range(16):
                for x in range(16):
                    img[y][x] = 0xD if (x, y) in ink else 1 if {(x - 1, y), (x, y - 1), (x - 1, y - 1)} & ink else 0
            put_picture(b, where, img)
    out.setdefault(STAND_TILES, []).append(fn)


# League icons (OBJ LZ 0x0EF23A, block tile = OBJ tile; 16x16): menu bar 日 勝 対 得 手 (30, EXIT kept), top-30
# keys 打 本 点 盗 / 防 勝 S 振, pitcher/batter 投 打. Small caps (name font) ink b, highlight c above, on 9; the
# 投/打 pair is ink 8, highlight 9 on b. As SF4's league_icons.
ICONS = 0x0EF23A
ICON_TEXT = {0x8E: "SCH", 0x6C: "STD", 0x6E: "VS", 0x80: "TM", 0x82: "PLR",
             0x40: "AVG", 0x42: "HR", 0x44: "RBI", 0x46: "SB", 0x48: "ERA", 0x4A: "W", 0x4C: "SV", 0x4E: "SO",
             0xA2: "H", 0xA4: "2B", 0xA6: "3B", 0xA8: "G", 0xAC: "CG", 0xAE: "IP",   # 安 二 三 試 完 回
             0x60: "PIT", 0x62: "HIT"}


def league_icons(out):
    def fn(b):
        gfxtext.BPP = 4
        for t, text in ICON_TEXT.items():
            ink_c, hi, bg = (8, 9, 0xB) if t in (0x60, 0x62) else (0xB, 0xC, 9)
            m = small_mask(text)
            x0, y0 = (16 - len(m[0])) // 2, 5
            ink = {(x0 + x, y0 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
            for X in range(1, 15):
                for Y in range(1, 15):
                    v = ink_c if (X, Y) in ink else hi if (X, Y + 1) in ink else bg
                    gfxtext._put(b, (t + X // 8 + 16 * (Y // 8)) * 32, X % 8, Y % 8, v)
    out.setdefault(ICONS, []).append(fn)


def stadium_kanji(out):
    def fn(b):
        gfxtext.BPP = 2
        for k, name in enumerate(STADIUMS):
            name = name.replace("/", "")
            m = tall_mask(name)
            if len(m[0]) > 47:
                m = tall_mask(name, bold=False)
            assert len(m[0]) <= 48, name
            x0 = (48 - len(m[0])) // 2
            for y in range(16):
                for x in range(48):
                    t = 12 * k + x // 8 + 6 * (y // 8)
                    on = 2 <= y < 2 + len(m) and 0 <= x - x0 < len(m[0]) and m[y - 2][x - x0] == "#"
                    gfxtext._put(b, t * 16, x % 8, y % 8, 1 if on else 0)
    for src in STAD_KANJI:
        out.setdefault(src, []).append(fn)


def fake_index(rows):
    """A synthetic raw index (8 metatiles x 8 block rows) for screens whose index is built by code: (bytes, (0,))
    to give Meta as its rom and index list."""
    return b"".join(m.to_bytes(2, "little") for r in rows + [[0] * 8] * (8 - len(rows)) for m in r), (0,)


# Options (BG1 4bpp): tiles $C8:F037, defs $CF:8FC0, metatiles numbered in order (no index list in ROM: see
# fake_index). Glyph 7, shadow 13 on 0, as SF4. Rows 20-23 cols 4-7 are the shared blank metatile: the last two
# labels start at col 8.
OPT_TILES, OPT_DEFS = 0x247037, 0x278FC0
OPT_INDEX = [[0, 1, 2, 3, 4, 5, 6, 0], [0, 7, 8, 9, 10, 11, 12, 0], [0, 13, 14, 15, 16, 17, 18, 0],
             [0, 19, 20, 21, 22, 23, 24, 0], [0, 25, 26, 27, 10, 11, 12, 0], [0, 0, 28, 29, 16, 17, 18, 0],
             [0, 0, 0, 30, 31, 32, 33, 0]]
OPT_LABELS = (OPT_TILES, OPT_DEFS, (), span(0x04, 0x0D) + span(0x12, 0x1B) + span(0x22, 0x81), 7, (0, 13), [
    ((1, 6, 10), "INNINGS"), ((4, 6, 10), "ERRORS"),      # イニング数 エラー設定
    ((7, 6, 10), "GAME TYPE"),                            # 試合展開
    ((10, 6, 10), "P1 AUTO"), ((13, 6, 10), "P2 AUTO"),   # P1オート P2オート
    ((16, 6, 10), "SOUND"), ((19, 8, 8), "HECKLING"),     # サウンド 野次
    ((22, 8, 8), "FAVORITE")])                            # ひいき (favourite team: none or one of 12)


# Option values: OBJ LZ $C4:9226, 16x16 sprite s = tiles (s//8)*32 + (s%8)*2 (+1, +16, +17); ink 8, shadow 12.
# (first sprite, sprites, English); the favourite-team values are the 12 teams.
OPT_VALUES = 0x221226
OPT_TEXT = [(5, 1, ""),                                                          # 回 (after the innings digit)
            (8, 2, "ON"), (10, 2, "OFF"),                                        # あり なし
            (12, 4, "NEVER"), (16, 4, "AT TIMES"), (20, 4, "OFTEN"),             # てっぺき たまには ズタボロ
            (24, 4, "SLUGFEST"), (28, 4, "CLOSE"), (32, 4, "PITCHING"),          # 打撃戦 白熱戦 投手戦
            (40, 4, "FIELDING"), (44, 4, "FLD+RUN"),                             # 守備のみ 守備&走塁
            (48, 4, "STEREO"), (52, 4, "MONO")] + [                             # ステレオ モノラル
    (56 + 4 * k, 4, t) for k, t in enumerate(["GIANTS", "SWALLOWS", "BAYSTARS", "DRAGONS", "TIGERS", "CARP", "LIONS",
                                               "FIGHTERS", "MARINES", "BUFFALOES", "BLUEWAVE", "HAWKS"])]


def opt_values(out):
    def fn(b):
        gfxtext.BPP = 4
        for first, n, text in OPT_TEXT:
            w = 16 * n
            m = [""]
            for gap in (1, 0):   # letters 1 px apart, else touching
                m = gfxtext.text_mask(text, bold=False, gap=gap) if text else [""]
                if len(m[0]) + 1 <= w:
                    break
            assert len(m[0]) + 1 <= w, text
            x0, y0 = (w - len(m[0])) // 2, (16 - len(m)) // 2
            ink = {(x0 + x, y0 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
            for X in range(w):
                for y in range(16):
                    v = 8 if (X, y) in ink else 12 if {(X - 1, y), (X, y - 1), (X - 1, y - 1)} & ink else 0
                    s = first + X // 16
                    t = (s // 8) * 32 + (s % 8) * 2 + (y // 8) * 16 + (X % 16) // 8
                    gfxtext._put(b, t * 32, X % 8, y % 8, v)
    out.setdefault(OPT_VALUES, []).append(fn)


def options(orig, out, metas):
    rom, idx = fake_index(OPT_INDEX)
    metas[OPT_DEFS] = Meta(rom, idx, bytearray(decompress(orig, OPT_DEFS)[0]))
    sf4gfx.LABELS, saved = [OPT_LABELS], sf4gfx.LABELS
    sf4gfx.labels(orig, out, metas)
    sf4gfx.LABELS = saved
    opt_values(out)


# Dream FA owner's office sign めざせ夢のチーム / オーナー室 (BG2 4bpp LZ $C1:CE91, map rows 1-5 cols 2-17, palette 3):
# paper 1 at x 7-124 y 6-34, brush ink 4 shaded 2/3, red seal 'd' (13) kept.
OWNER_SIGN = 0x20CE91
OWNER_RECT = [[0x2C04] + [0x2C05] * 5 + [0x2C06, 0x2C07, 0x2C08] + [0x2C05] * 6 + [0x2C09],
              [0x2C00 | t for t in span(0x13, 0x22)], [0x2C00 | t for t in span(0x2B, 0x3A)],
              [0x2C00 | t for t in span(0x42, 0x51)], [0x2C59, 0x2C5A] + [0x2C5B] * 4 + [0x2C00 | t for t in span(0x5C, 0x65)]]


def owner_sign(out):
    def fn(b):
        where, img = picture(b, OWNER_RECT)
        for y in range(3, 6):
            for x in range(3, 125):
                if img[y][x] in (3, 4):
                    img[y][x] = 2
        for y in range(6, 36):
            for x in range(7, 125):
                if img[y][x] != 13:
                    img[y][x] = 1
            for x in range(3, 7):   # brush strokes that ran onto the paper's edge
                if img[y][x] in (3, 4):
                    img[y][x] = 2
        for m, x0, y0 in ((tall_mask("AIM FOR A DREAM TEAM"), None, 9), (small_mask("OWNER'S OFFICE"), 111, 26)):
            # (ends at 111 so it starts right of x 48: x 16-47 of the bottom row is one tile repeated)
            x0 = x0 - len(m[0]) if x0 else 7 + (118 - len(m[0])) // 2
            ink = {(x0 + x, y0 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
            for x, y in ink:
                if (x + 1, y + 1) not in ink:
                    img[y + 1][x + 1] = 2
            for x, y in ink:
                img[y][x] = 4
        put_picture(b, where, img)
    out.setdefault(OWNER_SIGN, []).append(fn)


# Dream FA logo 夢のFA (BG1 4bpp LZ $C5:D61B at VRAM tile 1, map rows 1-8 cols 9-23, palette 3): 夢の = red 6 brush on
# dark green 4 (highlights 5) in the plate left of "FA" (x < 48). Redrawn: DREAM in red, white 14 outline.
FA_LOGO = 0x22D61B
FA_LOGO_RECT = [
    [0x2800, 0x2800, 0x2800, 0x2800, 0x2C01, 0x2C02, 0x2C03, 0x2C04, 0x2C05, 0x2C06, 0x2C07, 0x2C08, 0x2C09, 0x2C0A, 0x2C0B],
    [0x2800, 0x2800, 0x2800, 0x2C0C, 0x2C0D, 0x2C0E, 0x2C0F, 0x2C10, 0x2C11, 0x2C12, 0x2C13, 0x2C14, 0x2C15, 0x2C16, 0x2C17],
    [0x2800, 0x2800, 0x2800, 0x2C18, 0x2C19, 0x2C1A, 0x2C1B, 0x2C1C, 0x2C1D, 0x2C1E, 0x2C1F, 0x2C20, 0x2C16, 0x2C21, 0x2C22],
    [0x2800, 0x2C23, 0x2C24, 0x2C25, 0x2C26, 0x2C27, 0x2C28, 0x2C29, 0x2C2A, 0x2C2B, 0x2C2C, 0x2C13, 0x2C2D, 0x2C2E, 0x2800],
    [0x2800, 0x2C2F, 0x2C30, 0x2C31, 0x2C32, 0x2C33, 0x2C34, 0x2C35, 0x2C36, 0x2C37, 0x2C38, 0x2C1F, 0x2C39, 0x2800, 0x2800],
    [0x2C3A, 0x2C3B, 0x2C3C, 0x2C3D, 0x2C3E, 0x2C3F, 0x2C40, 0x2C41, 0x2C42, 0x2C43, 0x2C44, 0x2C45, 0x2C46, 0x2800, 0x2800],
    [0x2C47, 0x2C48, 0x2C49, 0x2C4A, 0x2C4B, 0x2C4C, 0x2C4D, 0x2C4E, 0x2C4F, 0x2C50, 0x2C51, 0x2800, 0x2800, 0x2800, 0x2800],
    [0x2C52, 0x2C53, 0x2C54, 0x2C55, 0xAC01, 0xAC02, 0xAC03, 0xEC03, 0xEC02, 0xEC01, 0x2800, 0x2800, 0x2800, 0x2800, 0x2800]]


def fa_logo(out):
    def fn(b):
        where, img = picture(b, FA_LOGO_RECT)
        for y in range(22, 62):
            for x in range(48):
                if img[y][x] in (5, 6):
                    img[y][x] = 4
        m = tall_mask("DREAM")
        x0, y0 = 15, 37
        ink = {(x0 + x, y0 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
        for x, y in ink:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (x + dx, y + dy) not in ink:
                        img[y + dy][x + dx] = 14
        for x, y in ink:
            img[y][x] = 6
        put_picture(b, where, img)
    out.setdefault(FA_LOGO, []).append(fn)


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
    stadium_people(orig, out)
    stadium_kanji(out)
    kobe_banner(out)
    title_logo(out)
    mini_logo(out)
    league_menu(orig, out, metas)
    standings(orig, out, metas)
    team_stats(orig, out, metas)
    player_stats(out)
    league_pick(out)
    card(out)
    badges(out)
    team_tags(out)
    league_icons(out)
    options(orig, out, metas)
    owner_sign(out)
    fa_logo(out)
    sf4_edit(out, sf4gfx.game_font, sf4gfx.GAME_FONT, GAME_FONT)
    sf4_edit(out, sf4gfx.hud_font, sf4gfx.HUD_FONT, HUD_FONT)
    sf4_edit(out, sf4gfx.ump_calls, sf4gfx.UMP_CALLS, UMP_CALLS)
    for dsrc, meta in metas.items():
        def defs(b, meta=meta):
            b[:] = meta.defs
        out.setdefault(dsrc, []).append(defs)
    return out
