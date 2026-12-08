"""Post-game newspaper (Mode 7 page built by bank $05; docs/re/sf1.md "Post-game newspaper").

Mode 7 chr: LZ block PAPER_CHR (256 tiles x 64 bytes, 8bpp linear; paper = tile 01's colours 3/4, ink 1).
Tiles $0D-$3C (kana + dakuten marks) are free in English:
  $0D-$13 masthead, $14-$17 "Manager", $18 2nd tile of "min",
  $19-$3A pool for the lines $05:C269 copies (quote 2 x 10, caption 2 x 5, password 4): loaded per page by
  names.s (m7_line) from LINE_GFX, one 10-tile image per line.
Names, stadium and manager names are sprites (names.s m7_*), not page tiles.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import namefont

PAPER_CHR = 0x0B41F6          # $16:C1F6 -> $7E:C000 -> VRAM high bytes 0000-3FFF
TEMPLATE, TW, TH = 0xC0AA, 78, 44   # $01:C0AA, page tile map copied by $05:C1F1
POS_TABLE = 0x2C3C3           # $05:C3C3: position -> tile word (P C 1B 2B 3B SS LF CF RF, then digits)
LINE_GFX = 0x1F8000           # bank $3F: 37 lines x 10 tiles x 64 bytes
BLANK = 0x01

MAST, MAST_N = 0x0D, 7
MANAGER, MANAGER_N = 0x14, 4
MIN2 = 0x18
# (map offset $05:C269 is called with, first pool tile, tiles): must match M7SLOTS in names.s
SLOTS = [(0x0D19, 0x19, 10), (0x0E19, 0x23, 10), (0x0799, 0x2D, 5), (0x0899, 0x32, 5), (0x0190, 0x37, 4)]
assert SLOTS[-1][1] + SLOTS[-1][2] <= 0x3D

# $05:C55D + 20*k, k = 0..36: 8 win quotes, 8 loss quotes (4 told twice), 2 captions, the password label.
# '>' = right-aligned (the second quote line hangs right, as the Japanese did).
LINES = [
    "Well, that's", ">about right.",              # まあ ざっと / こんなもんだな
    "An easy game", ">for us.",                    # らくな試合 / だったよ
    "It's all thanks", ">to my players.",          # すべて選手の / おかげです
    "When we win,", ">we win!",                    # 勝つときは / 勝つのだ
    "My team is", ">immortal!",                    # わがチームは / 不滅だ
    "Ha ha ha!", ">Easy! Easy!",                   # はっはっは / らくしょう らくしょう
    "Eh, they let us", ">win easily.",             # いやあ 軽く / 勝たせてもらいました
    "The game went", ">just as planned.",          # 理想的な / 試合展開でした
] + [
    "How pathetic", ">......",                     # なさけなや / ……
    "A game like that", ">is shameful.",           # あんな試合では / なさけない
    "To think it'd", ">end like this...",          # こんな結果で / 終わるとは……
    "Losing to a team", ">like that...",           # あんなチームに / 負けるなんて
] * 2 + [
    "Overjoyed", ">players",                       # よろこびの / 選手たち
    "Heartbroken", ">players",                     # ふかいかなしみの / 選手たち
    "Password",                                    # ぱすわーど
]
assert len(LINES) == 37

STADIUMS = {0x47: "Dome", 0x52: "Marine", 0x2B: "Rokko"}   # first BG3 code of the $01:BF00 stadium records
# $05:C431 + 10*team: puns on the 1992 managers' names (森 Mori, 山本 Yamamoto, 田淵 Tabuchi, 野村 Nomura,
# 仰木 Ogi, 藤田 Fujita, 近藤 Kondo, 金田 Kaneda) and the joke teams' (ブルー, タイガー, ホーク, メジャー, パック).
MANAGERS = ["Morimori", "Yamamomo", "Tapuchii", "Yamamomo", "Nomurachi", "Ougi", "Fushitaa", "Kontou",
            "Kanetaa", "Blue", "Morimori", "Kondou", "Tiger", "Hawk", "Major", "Pac"]
MANAGERS += MANAGERS[2:16]
assert len(MANAGERS) == 30
STADIUM_ID, MANAGER_ID = 504, 507   # pseudo player ids for their name strips (bank $20, id*40)

TINY = {
    "A": ".#. #.# ### #.# #.#", "B": "##. #.# ##. #.# ##.", "C": ".## #.. #.. #.. .##",
    "D": "##. #.# #.# #.# ##.", "E": "### #.. ##. #.. ###", "F": "### #.. ##. #.. #..",
    "G": ".## #.. #.# #.# .##", "H": "#.# #.# ### #.# #.#", "I": "# # # # #", "L": "#.. #.. #.. #.. ###",
    "O": ".#. #.# #.# #.# .#.", "P": "##. #.# ##. #.. #..", "R": "##. #.# ##. #.# #.#",
    "S": ".## #.. .#. ..# ##.", "V": "#.# #.# #.# #.# .#.", "W": "#...# #...# #.#.# #.#.# .#.#.",
    "1": ".#. ##. .#. .#. ###", "2": "##. ..# .#. #.. ###", "3": "##. ..# .#. ..# ##.",
}
# one-tile labels (tiny font): tile -> text
LABELS = {0x40: "AB", 0x44: "H", 0x46: "HR", 0x4A: "BB", 0x49: "E", 0x52: "IP", 0x47: "SO", 0x43: "R",
          0x48: "SB", 0x6C: "DP", 0x4C: "RF", 0x4D: "LF", 0x4E: "C", 0x4F: "SS", 0x50: "CF", 0x51: "P",
          0x42: "1B", 0x4B: "2B", 0x6B: "3B", 0x69: "W", 0x6A: "L"}
POSITIONS = [0x51, 0x4E, 0x42, 0x4B, 0x6B, 0x4F, 0x4D, 0x50, 0x4C]   # P C 1B 2B 3B SS LF CF RF


def ink(text, font="name"):
    """Ink pixels (x, y) of text, 1 px between glyphs; returns (set, width)."""
    pts, x = set(), 0
    for c in text:
        rows = TINY[c].split() if font == "tiny" else namefont.GLYPHS[c]
        for y, row in enumerate(rows):
            pts |= {(x + dx, y) for dx, p in enumerate(row) if p == "#"}
        x += len(rows[0]) + 1
    return pts, x - 1


def _paper(b, tile):
    b[tile * 64:tile * 64 + 64] = b[BLANK * 64:BLANK * 64 + 64]


def _stamp(b, tiles, pts, x0, y0):
    """Ink 1 into a row of tiles (canvas = len(tiles) * 8 px wide)."""
    for x, y in pts:
        X, Y = x0 + x, y0 + y
        assert 0 <= X < len(tiles) * 8 and 0 <= Y < 8, (tiles, X, Y)
        b[tiles[X // 8] * 64 + Y * 8 + X % 8] = 1


def _word(b, tiles, text, font="name", x0=None, y0=0):
    for t in tiles:
        _paper(b, t)
    pts, w = ink(text, font)
    assert w <= len(tiles) * 8, f"{text}: {w} px in {len(tiles)} tiles"
    _stamp(b, tiles, pts, (len(tiles) * 8 - w) // 2 if x0 is None else x0, y0)


def paper_chr(b):
    """Edit fn for the PAPER_CHR block."""
    _word(b, range(MAST, MAST + MAST_N), "Namcot Sports", x0=2)
    _word(b, range(MANAGER, MANAGER + MANAGER_N), "Manager", x0=0)
    _word(b, [0x53, MIN2], "min", x0=1)
    for tile, text in LABELS.items():
        _word(b, [tile], text, "tiny", y0=1)
    _word(b, [0x45, 0x55], "AVG", "tiny", y0=1)          # 打率 (template cells remapped to $45 $55)
    _word(b, [0x5A, 0x54, 0x57], "Team", x0=2)           # チーム after the big team letter


# Headline ribbon: [team letter] + 快勝/大勝/惜敗/完敗/優勝 + !!!. names.s m7_banner picks one 22-tile image
# (11 x 2 tiles, 88 x 16 px, cols 7-17 of template rows 7-8 -> tiles $EA-$FF) by result instead of the game's
# three glyph DMAs. Block HEAD_CHR is decompressed to $7E:C000; image k at tile 22*k.
HEAD_CHR = 0x0B943C
HEADLINES = ["WINS EASY!", "WINS BIG!!", "EDGED OUT!", "IS CRUSHED", "WINS TITLE"]  # 快勝 大勝 惜敗 完敗 優勝
RED, YELLOW, BLUE = 5, 47, 12


def headlines(b):
    import gfxtext
    for k, text in enumerate(HEADLINES):
        rows = gfxtext.text_mask(text, bold=False, gap=0)
        h, w = len(rows), len(rows[0])
        assert w + 2 <= 88 and h + 2 <= 16, text
        ink = {(x, y) for y, r in enumerate(rows) for x, p in enumerate(r) if p == "#"}
        x0, y0 = 2, (16 - h) // 2           # left: reads on from the team letter
        img = [[RED] * 88 for _ in range(16)]
        for x, y in ink:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    img[y0 + y + dy][x0 + x + dx] = BLUE
        for x, y in ink:
            img[y0 + y][x0 + x] = YELLOW
        for row in range(2):
            for col in range(11):
                t = 22 * k + row * 11 + col
                for y in range(8):
                    b[t * 64 + y * 8:t * 64 + y * 8 + 8] = bytes(img[row * 8 + y][col * 8:col * 8 + 8])


def _tmpl(orig):
    return bytearray(orig[TEMPLATE:TEMPLATE + TW * TH])


def template_edit(orig):
    """ROM_EDITS fn: the page template and the position table."""
    t = _tmpl(orig)

    def put(row, col, tiles):
        for i, v in enumerate(tiles):
            t[row * TW + col + i] = v

    assert bytes(t[3 * TW + 4:3 * TW + 13]) == bytes.fromhex("212d161e20192a541e"), "masthead"
    put(3, 4, list(range(MAST, MAST + MAST_N)) + [0x61, 0x61])
    put(2, 10, [BLANK])                                  # ゜ over ぽ
    assert bytes(t[24 * TW + 31:24 * TW + 35]) == bytes.fromhex("123a2014"), "kantoku"
    put(24, 31, range(MANAGER, MANAGER + MANAGER_N))
    assert t[39 * TW + 26] == 0x53 and t[39 * TW + 27] == BLANK, "min"
    put(39, 27, [MIN2])
    assert bytes(t[33 * TW + 19:33 * TW + 21]) == bytes.fromhex("4045"), "avg"
    put(33, 19, [0x45, 0x55])
    assert bytes(t[7 * TW + 7:7 * TW + 20]) == bytes.fromhex("ecedf0f1f4f5f8f9fcfdeaeaea"), "headline"
    put(7, 7, [0x67] + list(range(0xEA, 0xF5)) + [0x67])   # $67 = plain ribbon red
    put(8, 7, [0x67] + list(range(0xF5, 0x100)) + [0x67])
    pos = bytearray(orig[POS_TABLE:POS_TABLE + 18])
    assert pos[4:10:2] == bytes((3, 4, 5)), "positions"
    pos[0::2] = bytes(POSITIONS)
    return [(TEMPLATE, bytes(t)), (POS_TABLE, bytes(pos))]


def line_images(chr_block):
    """37 x 10 tiles of 8bpp page graphics (LINES), each a 80 px line on the paper texture."""
    blank = chr_block[BLANK * 64:BLANK * 64 + 64]
    out = bytearray()
    for k, text in enumerate(LINES):
        room = 80 if k < 32 else 40 if k < 36 else 32
        right = text.startswith(">")
        pts, w = ink(text.lstrip(">"))
        assert w <= room, f"line {k} {text!r}: {w} > {room} px"
        img = bytearray(blank * 10)
        x0 = room - w if right else 0
        for x, y in pts:
            X = x0 + x
            img[X // 8 * 64 + y * 8 + X % 8] = 1
        out += img
    return bytes(out)
