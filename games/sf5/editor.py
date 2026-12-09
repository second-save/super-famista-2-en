"""SF5 PERFECT PLAYER EDITOR, BG1 (4bpp LZ 0x065193, metatile defs LZ 0x132BF5, six screen indices at
$B2:9F8D + $80n): 0 player list, 1 NAME DRAW, 2 batter data, 3 pitcher data, 4/5 SAVE (one per list layout).

Labels (green boxes: fill 8, ink D, shadow 9) are redrawn in place. Short English frees the outer columns of
背番 / 人気 / スタミナ (set to the solid fill tile $12A); their tiles go to the labels that shared tiles with a longer
one (打 with 打順, 守 with 守備, 左's top right with 右), so each can say something else.
Titles (ink F, shadow 4 on 0) keep text off cells whose tile is drawn elsewhere too (asserted).
"""
from famlz import decompress
import gfxtext
from fa import spleen_line
from gfx import Meta, paint, picture, put_picture, tall_mask

TILES, DEFS = 0x065193, 0x132BF5
INDEX = tuple(0x191F8D + 0x80 * k for k in range(6))
FREE = [0x175, 0x178, 0x17D, 0x180, 0x179, 0x17C, 0x181, 0x184, 0x195, 0x198, 0x19B]
FILL = 0x19E   # a freed tile, painted solid label green (colour 8)
BLANKED = [(2, 24, 7), (2, 24, 10), (2, 25, 7), (2, 25, 10),        # 背番 -> NO.
           (2, 24, 17), (2, 24, 20), (2, 25, 17), (2, 25, 20),      # 人気 -> POP
           (3, 12, 19), (3, 12, 22), (3, 13, 19), (3, 13, 22)]      # スタミナ -> STA
# (screen, top row, first col, width in tiles, text); cells listed in REWIRE get free tiles first
LABELS = [(2, 7, 3, 4, "NAME"), (2, 10, 3, 4, "TEAM"), (2, 10, 12, 4, "ORDER"),
          (2, 15, 3, 2, "THR"), (2, 15, 10, 2, "BAT"), (2, 15, 17, 4, "POS"),
          (2, 18, 5, 2, "AVG"), (2, 18, 13, 2, "HR"), (2, 18, 21, 2, "RBI"),
          (2, 21, 5, 2, "SPD"), (2, 21, 13, 2, "DEF"), (2, 21, 21, 2, "ARM"),
          (2, 24, 8, 2, "NO."), (2, 24, 18, 2, "POP"),
          (3, 12, 12, 2, "ERA"), (3, 12, 20, 2, "STA"),
          (3, 15, 6, 2, ">"), (3, 15, 13, 2, "<"), (3, 15, 20, 2, "v"),   # 右 左 下: break direction arrows
          (3, 18, 10, 2, "TOP"), (3, 21, 10, 2, "MID"), (3, 18, 12, 2, "")]   # 最速 中速 (km/h): 速 is shared
REWIRE = [(2, r, c) for r in (15, 16) for c in (10, 11)] + \
         [(2, r, c) for r in (21, 22) for c in (13, 14)] + [(3, 15, 14)]
ARROW = ["......#....",
         "......##...",
         "......###..",
         "##########.",
         "###########",
         "##########.",
         "......###..",
         "......##...",
         "......#...."]
ARROWS = {">": ARROW, "<": [r[::-1] for r in ARROW],
          "v": ["".join(ARROW[len(ARROW) - 1 - y][x] for y in range(len(ARROW))) for x in range(len(ARROW[0]))]}
# (screen, top row, col0, col1, [(x from col0, text)], x ranges kept blank: cells whose tile is drawn elsewhere).
# Anchor x: the text's centre (c), left (l) or right end (r). Spleen, proportional.
TITLES = [(0, 1, 3, 26, [(96, "c", "PLAYER EDITOR")], [(16, 31), (160, 167)]),
          (2, 2, 5, 26, [(92, "c", "ENTER PLAYER DATA")], [(0, 7)]),
          (4, 2, 2, 29, [(116, "c", "SAVE EDITS?")], [(56, 63), (168, 175)])]
BUTTONS = [((1, 16, 20), "ABC"), ((1, 19, 20), "abc")]   # ひらがな / カタカナ: the two stamp fonts (stampfont.py)

# Data screen values: BG3 2bpp LZ 0x132129 (loaded by $87:B226 for the editor only), 16x16 glyphs: code c = tiles
# c, c+1 / c+2, c+3, ink 1 shadow 3. Tables at $84:E0D6: hands 右 左 両 (one code each), then 6 positions x 4 codes
# (監督 投手 捕手 内野手 外野手 内外野手, $8C blank): rewritten to one English glyph each (MGR spans two).
VALUE_SHEET = 0x132129
VALUE_GLYPHS = [([0x30], "R"), ([0x2C], "L"), ([0x60], "S"),
                ([0x90, 0x94], "MGR"), ([0x20], "P"), ([0x88], "C"), ([0x64], "IF"), ([0x6C], "OF"), ([0x68], "UT")]
POSITIONS = 0x260D9
POSITIONS_OLD = bytes.fromhex("90948c8c 20248c8c 88248c8c 6468248c 6c68248c 646c6824")
POSITIONS_NEW = bytes.fromhex("90948c8c 208c8c8c 888c8c8c 648c8c8c 6c8c8c8c 688c8c8c")

# NAME DRAW help sprites, OBJ 4bpp LZ 0x0FB776 (16 tiles a row): (first tile row, x0 px, x1 px, text, ink).
# Help ink E on 5, warning ink 1 on 5; each text stays inside the tiles of the Japanese it replaces.
HELP_SHEET = 0x0FB776
HELP = [(0, 48, 79, "DRAW", 0xE), (2, 48, 79, "ERASE", 0xE), (4, 48, 79, "BACK", 0xE),   # かく けす もどる
        (4, 80, 127, "ALL", 0xE), (6, 80, 127, "LEFT", 0xE), (8, 80, 127, "RIGHT", 0xE),  # 全部 左半分 右半分
        (6, 0, 79, "WHICH TEAM?", 0xE), (8, 0, 79, "WHICH PLAYER?", 0xE),               # どのチーム/選手ですか
        (10, 48, 127, "DRAW A NAME", 1), (12, 32, 111, "TO CONTINUE!", 1)]              # 名前を描かないと進めません！
QUESTION = [".##.", "#..#", "..#.", ".#..", "....", ".#.."]

_meta = None


def help_mask(text):
    """tall_mask (thin) with a trailing '?' (the name font has none)."""
    rows = tall_mask(text.rstrip("?"), bold=False)
    if text.endswith("?"):
        rows = [r + "." + QUESTION[y // 2] for y, r in enumerate(rows)]
    return rows


def meta(orig):
    """The edited Meta (cached: defs and index edits come from the same object)."""
    global _meta
    if _meta is None:
        m = Meta(orig, INDEX, bytearray(decompress(orig, DEFS)[0]))
        m.raw = {}
        def put(s, r, c, t):
            o = m.idx[s] + 2 * ((r // 4) * 8 + c // 4)
            if m.uses[m.patch.get(o, orig[o] | orig[o + 1] << 8)] > 1:
                at, data = m.own(s, r, c)
                m.raw[at] = data
            m.set(s, r, c, t)
        for s, r, c in BLANKED:
            put(s, r, c, FILL)
        for (s, r, c), t in zip(REWIRE, FREE):
            put(s, r, c, t)
        _meta = m
    return _meta


def mask(text):
    return ARROWS[text] if text in ARROWS else tall_mask(text, bold=len(text) < 3)


def button(b, rect, text):
    where, img = picture(b, rect, 4)
    m = tall_mask(text)
    w = len(img[0])
    x0 = (w - len(m[0])) // 2
    g = {(x0 + x, 2 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
    edge = {(x + dx, y + dy) for x, y in g for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - g
    for y in range(16):
        for x in range(w):
            p = (x, y)
            img[y][x] = (0xA if p in g and (x, y + 1) not in g else 4 if p in g else 1 if p in edge else
                         0xE if {(x - 1, y), (x, y - 1), (x - 1, y - 1)} & (g | edge) else 0xF)
    put_picture(b, where, img)


def edits(orig):
    m = meta(orig)

    def tiles(b):
        gfxtext.BPP = 4
        for s, r, c, n, text in LABELS:
            paint(b, m.rect(s, r, c, r + 1, c + n - 1), mask(text), 0xD, 9, 8)
        for s, r, c0, c1, parts, blank in TITLES:
            where, img = picture(b, m.rect(s, r, c0, r + 1, c1), 4)
            ink = set()
            for at, align, text in parts:
                rows = spleen_line(text)
                x0 = at - {"c": len(rows[0]) // 2, "l": 0, "r": len(rows[0])}[align]
                ink |= {(x0 + x, y) for y, row in enumerate(rows) for x, p in enumerate(row) if p == "#"}
            for y in range(16):
                for x in range(len(img[0])):
                    img[y][x] = 4 if (x, y) in ink else 0xF if {(x - 1, y), (x, y - 1)} & ink else 0
            assert not any(img[y][x] for y in range(16) for a, z in blank for x in range(a, z + 1)), s
            assert max(x for x, _ in ink) + 1 < len(img[0]), s
            put_picture(b, where, img)
        for y in range(8):
            for x in range(8):
                gfxtext._put(b, FILL * 32, x, y, 8)
        for (s, r, c), text in BUTTONS:
            button(b, m.rect(s, r, c, r + 1, c + 7), text)

    def defs(b):
        b[:] = m.defs

    def values(b):
        for codes, text in VALUE_GLYPHS:
            rect = [[t for c in codes for t in (c, c + 1)], [t for c in codes for t in (c + 2, c + 3)]]
            paint(b, rect, spleen_line(text), 1, 3, 0, y0=0, bpp=2)
    def help_sprites(b):
        for row, x0, x1, text, ink in HELP:
            rect = [[16 * (row + k) + c for c in range(x0 // 8, x1 // 8 + 1)] for k in (0, 1)]
            paint(b, rect, help_mask(text), ink, 5, 5, bpp=4)
    return {TILES: [tiles], DEFS: [defs], VALUE_SHEET: [values], HELP_SHEET: [help_sprites]}


def raw(orig):
    assert orig[POSITIONS:POSITIONS + len(POSITIONS_OLD)] == POSITIONS_OLD
    return {**meta(orig).raw, POSITIONS: POSITIONS_NEW}
