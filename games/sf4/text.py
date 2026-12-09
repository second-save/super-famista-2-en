"""SF4 strings of the `$87:BAC0` engine (length byte, then tile bytes; tile = byte | $EE) redrawn in English.

A header is two strings (top tile row, bottom tile row) over glyph tiles of one LZ sheet. HEADERS groups the
headers of a sheet: the union of their original tiles is the pool. English is set in character cells: each letter
used on the sheet gets two pool tiles (top, bottom) holding a Spleen 8x16 glyph with a drop shadow, shared by every
string of the sheet. Strings are rewritten in place (never longer), centred with the sheet's blank tile.
edits(orig) -> ({sheet src: edit fn}, {file offset: new string bytes}) for tools/build_sf4.py.
Strings and sheets are found with tools/debug/sf4_scene.sh (STR=1) + tools/strsheet4.py + tools/vramsrc.py.
"""
import gfxtext
from famlz import decompress

# (sheet LZ src, fill, shadow, [(top string, bottom string, English)])
HEADERS = [
    (0x169EB3, 1, 3, [
        (0x0422E1, 0x0422F8, "PITCHER SELECT"),   # 先発投手を選んで下さい (1P)
        (0x042C7C, 0x042C93, "PITCHER SELECT"),   # (2nd side)
        (0x04230F, 0x042322, "BATTING ORDER"),    # 打順を決めて下さい
        (0x042CAA, 0x042CBD, "BATTING ORDER"),
        # in-game substitution menu (START between pitches): TIGHT, the game centres "noun + を選んで下さい" from the
        # string lengths and lists the items left-aligned
        (0x022DCF, 0x022DD8, "COMMAND"),          # コマンド
        (0x022DE1, 0x022DF0, " - SELECT"),        # を選んで下さい (also after 代打 / リリーフ ...)
        (0x022DFF, 0x022E04, "PH"),               # 代打
        (0x022E09, 0x022E12, "PR 1B"),            # 1塁代走
        (0x022E1B, 0x022E24, "PR 2B"),            # 2塁代走
        (0x022E2D, 0x022E36, "PR 3B"),            # 3塁代走
        (0x022E3F, 0x022E48, "SWITCH"),           # スイッチ
        (0x022E51, 0x022E56, "END"),              # 終了
        (0x022E5B, 0x022E64, "RELIEF"),           # リリーフ
        (0x022E6D, 0x022E76, "FIELDERS"),         # 野手交代
        (0x022E7F, 0x022E88, "SUBS"),             # 交代野手
    ]),
]


TIGHT = set(range(0x022DCF, 0x022E89))   # top strings written at their own length (substitution menu)
# Substitution headers "noun + suffix" ($84:ABEB..): (suffix LDX operand, its column, [(noun LDX operand, noun)]).
# One suffix call serves the 8-cell nouns, col 15 centres COMMAND (the common one) exactly, RELIEF within 4 px; PH has its own (centred: 10 + 2 + 9 cells).
HEADER_X = [(0x22C03, 15, [(0x22BEF, "COMMAND"), (0x22C4D, "PR 1B"), (0x22C69, "PR 2B"), (0x22C85, "PR 3B"),
                           (0x22CA2, "RELIEF"), (0x22CBF, "SUBS")]),
            (0x22C32, 12, [(0x22C1E, "PH")])]


def header_x(orig):
    """Noun + suffix headers: each noun right-aligned against its suffix, both re-placed by their LDX #$9080+2*col
    (top row, bottom row +$40). {offset: operand}."""
    out = {}

    def place(at, c):
        assert orig[at - 1] == 0xA2 and orig[at + 9] == 0xA2, hex(at)
        out[at] = (0x9080 + 2 * c).to_bytes(2, "little")
        out[at + 10] = (0x90C0 + 2 * c).to_bytes(2, "little")
    for suf, col, nouns in HEADER_X:
        place(suf, col)
        for at, noun in nouns:
            place(at, col - len(noun))
    return out


def string(rom, src):
    return list(rom[src + 1:src + 1 + rom[src]])


def cell(ch):
    """16 rows x 8 px of colour indices (1 ink, 2 shadow) for one character, ink centred left of the shadow."""
    img = [[0] * 8 for _ in range(16)]
    if ch == " ":
        return img
    m = gfxtext.bdf()[ch]   # 16 rows, baseline kept
    x0 = max(0, (7 - len(m[0])) // 2)
    for y, row in enumerate(m):
        for x, c in enumerate(row):
            if c == "#":
                img[y][x0 + x] = 1
                for a, b in ((1, 0), (1, 1), (0, 1)):
                    if x0 + x + a < 8 and y + b < 16 and not img[y + b][x0 + x + a]:
                        img[y + b][x0 + x + a] = 2
    return img


def put_cell(block, top, bot, ch, fill, shadow):
    img = cell(ch)
    for half, t in ((0, top), (8, bot)):
        for y in range(8):
            for x in range(8):
                v = {0: 0, 1: fill, 2: shadow}[img[half + y][x]]
                gfxtext._put(block, t * 16, x, y, v)


def edits(orig, headers=None, league=None, tight=None):
    """SF4's tables by default; SF5 passes its own (games/sf5/text.py)."""
    headers, league, tight = (HEADERS, LEAGUE_STRINGS, TIGHT) if headers is None else (headers, league or {},
                                                                                         tight or set())
    gfxtext.BPP = 2
    sheets, strings = {}, {}
    for src, fill, shadow, items in headers:
        block = decompress(orig, src)[0]
        used = sorted({b for top, bot, _ in items for b in string(orig, top) + string(orig, bot)})
        blank = next(i for i in range(len(block) // 16) if not any(block[i * 16:i * 16 + 16]))
        pool = [b for b in used if b != blank]
        letters = sorted({c for *_, text in items for c in text} - {" "})
        assert 2 * len(letters) <= len(pool), f"sheet {src:#x}: {len(letters)} letters, pool {len(pool)}"
        tiles = {c: (pool[2 * i], pool[2 * i + 1]) for i, c in enumerate(letters)}
        for top, bot, text in items:
            width = len(string(orig, top))
            assert len(string(orig, bot)) == width and len(text) <= width, f"{text} does not fit {width} cells"
            pad = [] if top in tight else [blank] * ((width - len(text)) // 2)
            for s, half in ((top, 0), (bot, 1)):
                cells = pad + [tiles[c][half] if c != " " else blank for c in text]
                strings[s] = bytes([len(cells), *cells])

        def fn(b, used=used, tiles=tiles, fill=fill, shadow=shadow):
            for t in used:
                b[t * 16:t * 16 + 16] = bytes(16)
            for c, (top, bot) in tiles.items():
                put_cell(b, top, bot, c, fill, shadow)
        sheets[src] = fn
    for off, text in league.items():
        n = orig[off]
        assert len(text) <= n, f"{text!r} longer than {n} cells"
        strings[off] = bytes([n, *(league_code(c) for c in text.ljust(n))])
    return sheets, strings


# League font (BG3 LZ $A5:AFC2, 8x16 pairs drawn by $87:BAEA): '0'-'9' = 0,2..$12, 'A'-'E' = $16-$1E, ' ' = $20,
# 'F'-'Z' = $22-$4A, '-' $4C, '.' $4E. Strings rewritten in place (padded with spaces).
def league_code(c):
    if c.isdigit():
        return 2 * int(c)
    if c == " ":
        return 0x20
    if c in "-.":
        return 0x4C + 2 * "-.".index(c)
    i = ord(c) - ord("A")
    return 0x16 + 2 * i if i < 5 else 0x22 + 2 * (i - 5)


LEAGUE_STRINGS = {0x28FDE: " DONE",        # 試合消化 (after "0": games played)
                  0x28FE5: "FINISHED",     # 全日程終了 (season over)
                  0x26EEE: "TEAM STATS",   # チーム内打撃成績 (team batting)
                  0x26EF9: "TOTAL",        # チーム内合計
                  0x271E5: "TEAM PITCH",   # チーム内投手成績
                  0x27958: "HITTERS",      # 打撃30傑 (top 30 batters)
                  0x27BB2: "PITCHERS"}     # 投手30傑
