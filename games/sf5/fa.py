"""Dream FA dialogue in English: fa_script.txt re-encoded with an 8x16 Spleen sheet that replaces the owner scene's
BG3 font (LZ 0x24A6A5: codes c / c+$10, rows $x0 with x even). Scripts go to free space and their pointers move;
the four `LDA #$DBxx` replies stay in their bank $86 region."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import gfxtext
import sf5_script
from famlz import decompress
sys.path.insert(0, str(Path(__file__).parent))
from gfx import FA_LOGO, Meta, picture, put_picture, tall_mask   # noqa: E402 (games/sf5/gfx.py)

FONT = sf5_script.FONT
SCRIPT = Path(__file__).with_name("fa_script.txt")
CHARS = " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?'-:;&$()\""
CODES = [r * 32 + i for r in range(8) for i in range(16)]   # 128 cells
CODE = dict(zip(CHARS, CODES))
REPLIES = (0x35AAB, 0x35B80)   # original bank $86 region of the replies


def read():
    """{original offset: script text}."""
    out, cur = {}, None
    for line in SCRIPT.read_text(encoding="utf-8").splitlines():
        if line.startswith("@"):
            cur = int(line[1:], 16)
            out[cur] = ""
        elif line and not line.startswith("#"):
            out[cur] += line
    return out


def encode(text, width):
    """Text -> bytes; checks line width (cells) and 3 lines a page."""
    out, line, lines, w = bytearray(), "", 1, width
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "{":
            j = text.index("}", i)
            b = bytes.fromhex(text[i + 1:j])
            if b[0] == 0xF9:
                w = 12 if b[1] == 4 else width
            if b[0] in (0xFA, 0xF3, 0xF9):
                lines = 1
            out += b
            i = j + 1
            continue
        if ch == "/":
            assert len(line) <= w, f"too wide ({len(line)} > {w}): {line!r}"
            out.append(0xFE)
            line, lines = "", lines + 1
        else:
            assert lines <= 3, f"4th line: {text[:i + 1]!r}"
            out.append(CODE[ch])
            line += ch
        i += 1
    assert len(line) <= w, line
    return bytes(out)


def scripts():
    """{original offset: bytes}."""
    return {off: encode(t, 8 if off < REPLIES[1] else 16) for off, t in read().items()}


def font(b):
    """Spleen glyphs: ink 3, shadow 1 right and below, as the Japanese."""
    f = gfxtext.bdf()
    for ch, c in CODE.items():
        g = f[ch] if ch != " " else []
        w = len(g[0]) if g else 0
        x0 = max(0, (7 - w) // 2)
        cell = [[0] * 8 for _ in range(16)]
        ink = {(x0 + x, y) for y, row in enumerate(g) for x, p in enumerate(row) if p == "#" and x0 + x < 8}
        for x, y in ink:
            for dx, dy in ((1, 0), (0, 1), (1, 1)):
                if x + dx < 8 and y + dy < 16 and (x + dx, y + dy) not in ink:
                    cell[y + dy][x + dx] = 1
        for x, y in ink:
            cell[y][x] = 3
        for half in (0, 1):
            t = (c + 16 * half) * 16
            for y in range(8):
                row = cell[8 * half + y]
                b[t + 2 * y] = sum((row[x] & 1) << (7 - x) for x in range(8))
                b[t + 2 * y + 1] = sum((row[x] >> 1) << (7 - x) for x in range(8))


def spleen_line(text, gap=1):
    """Text -> 16 rows ('#'/'.') in Spleen 8x16, untrimmed so every label shares one baseline."""
    f = gfxtext.bdf()
    rows = [""] * 16
    for i, ch in enumerate(text):
        g = f[ch] if ch != " " else ["...."] * 16
        for y in range(16):
            rows[y] += ("." * gap if i else "") + g[y]
    return rows


# FA text sheet (BG3 2bpp LZ $CA:9FFD), drawn by the word-string engine $8A:A04D (strings in bank $86: a word per
# 8x16 cell, FFFD toggles 16x16 cells). Label = its tile columns (top row; bottom = +$10), ink 3 on 0, text rows 1-14.
FA_SHEET = 0x251FFD
FA_LABELS = [([0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06], "New game"),          # はじめからやる ($86:E5FA)
             ([0x07, 0x08, 0x09, 0x0A, 0x0B, 0x0C], "Erase"),                   # データを消す ($86:E606)
             ([0x0D, 0x0E, 0x0F] + list(range(0x20, 0x28)), "Erase which?")]   # どのデータを消しますか ($86:E610)


# Bonus awards ($86:BE34-$86:BF32, one string per line, JSL $8A:A04D at AWARD_CALLS; the caller's `LDA #lo / STA $88 /
# LDA #$0086 / STA $8A` sits 10 bytes before). Japanese: name in 16x16 cells padded to 12 cells, unit 人/点 and ×
# (16x16), then "2000P=" in the digit font; the code writes the count in cells 10-11 and the amount after.
# English: name in 8x16 cells drawn into the Japanese names' tiles (AWARD_POOL, identical cells shared), the unit cell
# blank, × and the rest as they were; the strings move to free space.
AWARD_CALLS = [0x33D00, 0x33D16, 0x33D2C, 0x33D42, 0x33D58, 0x33D6E, 0x33D84]
AWARDS = ["3+ Hits", "2+ Homers", "3+ RBI", "2+ Steals", "5+ Ks", "Margin", "Win"]
# 猛打賞 ２ホーマー賞 ３打点賞 ２盗塁賞 ５奪三振賞 点差賞 勝利賞 (Ks = strikeouts; margin = runs ahead)
AWARD_POOL = list(range(0x28, 0x30)) + list(range(0x40, 0x50)) + list(range(0x60, 0x6E))
BLANK = 0x20AD


def cells(text, gap=1):
    """Text -> list of 8x16 cells, each a tuple of 16 row strings of 8 pixels."""
    m = spleen_line(text, gap)
    w = -(-len(m[0]) // 8) * 8
    m = [r.ljust(w, ".") for r in m]
    return [tuple(r[8 * k:8 * k + 8] for r in m) for k in range(w // 8)]


def award_cells():
    """({cell: tile}, [[tile, ..] per award]) with identical cells drawn once."""
    tiles, out = {}, []
    for name in AWARDS:
        row = []
        for c in cells(name):
            if c not in tiles:
                assert len(tiles) < len(AWARD_POOL), "award names: pool full"
                tiles[c] = AWARD_POOL[len(tiles)]
            row.append(0x2000 | tiles[c])   # map word: palette/priority as the Japanese strings
        assert len(row) <= 9, name   # the count takes cells 10-11
        out.append(row)
    return tiles, out


def put_cell(b, t, cell, dy=-1):
    """Draw a 16-row cell (ink 3) at tile column t (top t, bottom t+$10) of a 2bpp sheet; dy shifts it up."""
    for half in (0, 1):
        off = (t + 16 * half) * 16
        for y in range(8):
            lo = 0
            for x in range(8):
                Y = 8 * half + y - dy
                lo |= (0 <= Y < 16 and cell[Y][x] == "#") << (7 - x)
            b[off + 2 * y] = b[off + 2 * y + 1] = lo


def award_strings(orig):
    """New word strings, one per award, from the original tails (× and the digit-font part)."""
    _, rows = award_cells()
    out = []
    for call, row in zip(AWARD_CALLS, rows):
        o = 0x30000 + int.from_bytes(orig[call - 9:call - 7], "little") - 0x8000
        words = []
        while True:
            w = int.from_bytes(orig[o:o + 2], "little")
            o += 2
            words.append(w)
            if w == 0xFFFF:
                break
        ws = [i for i, w in enumerate(words) if w == 0xFFFD]
        tail = [BLANK, BLANK, 0xFFFD] + words[ws[2] + 2:] if len(ws) > 2 else [0xFFFF]   # drop the unit (人/点)
        new = row + [BLANK] * (12 - len(row)) + tail if len(ws) > 2 else row + tail
        out.append(b"".join(w.to_bytes(2, "little") for w in new))
    return out


def awards(b):
    tiles, _ = award_cells()
    for cell, t in tiles.items():
        put_cell(b, t, cell, dy=0)


def fa_labels(b):
    for tops, text in FA_LABELS:
        w = 8 * len(tops)
        m = spleen_line(text)
        if len(m[0]) > w:
            m = spleen_line(text, gap=0)
        assert len(m[0]) <= w, text
        for k, t in enumerate(tops):
            for half in (0, 1):
                off = (t + 16 * half) * 16
                for y in range(8):
                    lo = hi = 0
                    for x in range(8):
                        X, Y = 8 * k + x, 8 * half + y - 1   # one row up: Spleen caps sit on rows 3-12
                        on = 0 <= Y < 16 and X < len(m[0]) and m[Y][X] == "#"
                        lo |= on << (7 - x)
                        hi |= on << (7 - x)
                    b[off + 2 * y], b[off + 2 * y + 1] = lo, hi


# Money ($86:E635, A = amount in units of 1000万 = 10M yen, Y = map offset, 10 cells): Japanese [d][d]億[d]000万 ->
# English right-aligned "ddd0M" (millions of yen): 4 cells skipped (the caller clears them), 3 digits (leading zeros
# blank, as the original), a literal 0, then the 万 glyph (tiles $14C/$14D of the digit block) redrawn as "M".
MONEY_AT = 0x3663D   # $86:E63D, after the zero test
MONEY_OLD = bytes.fromhex("85 00 22 b7 dd 87 a5 04 20 bf e6")
MONEY_NEW = bytes.fromhex(
    "85 00 22 b7 dd 87"             # STA $00 / JSL $87:DDB7 (digits -> $02 $04 $06 $08)
    "c8 c8 c8 c8 c8 c8 c8 c8"       # 4 blank cells
    "a5 04 20 bf e6 c8 c8"          # hundreds (blank if 0)
    "a5 02 05 04 aa a5 06 20 ba e6 c8 c8"          # tens (blank if nothing before)
    "a5 02 05 04 05 06 aa a5 08 20 ba e6 c8 c8"    # ones
    "a9 00 00 20 c7 e6 c8 c8"       # 0
    "a9 4c 21 22 7f 9f 8a"          # M (16x16 cell)
    "98 18 69 04 00 a8 6b")         # Y += 4, RTL
DIGITS = 0x25B5C5   # BG3 digit block (tile $140 = offset 0): 万 = $14C/$14D over $15C/$15D
M_GLYPH = ["##...##", "###.###", "###.###", "#######", "##.#.##", "##.#.##", "##...##", "##...##", "##...##",
           "##...##", "##...##", "##...##", "##...##", "##...##"]   # rows 1-14, ink 3, shadow 1 right/below


def money_glyph(b):
    ink = {(x, y + 1) for y, row in enumerate(M_GLYPH) for x, p in enumerate(row) if p == "#"}
    for k, t in enumerate((0x0C, 0x0D)):
        for half in (0, 1):
            off = (t + 16 * half) * 16
            for y in range(8):
                lo = hi = 0
                for x in range(8):
                    X, Y = 8 * k + x, 8 * half + y
                    v = 3 if (X, Y) in ink else 1 if {(X - 1, Y), (X, Y - 1), (X - 1, Y - 1)} & ink else 0
                    lo |= (v & 1) << (7 - x)
                    hi |= (v >> 1) << (7 - x)
                b[off + 2 * y], b[off + 2 * y + 1] = lo, hi


def patch_money(rom, orig):
    assert orig[MONEY_AT:MONEY_AT + len(MONEY_OLD)] == MONEY_OLD
    assert len(MONEY_NEW) <= 0x3669F - MONEY_AT   # up to the zero path at $86:E69F
    rom[MONEY_AT:MONEY_AT + len(MONEY_NEW)] = MONEY_NEW


# FA player info line (BG3, $86:C690..: name, position, bats or throws, AVG/HR or ERA, salary), cells of FA_SHEET:
# positions 投手 捕手 内野手 外野手 (strings $86:C86C-$86:C880) by glyph: 投 P, 捕 C, 内 I, 外 O, 野 F, 手 blank;
# bats/throws strings $86:C898-$86:C8B8 (右打ち 左打ち 両打ち 右投げ 左投げ) rewritten as B:R B:L B:S T:R T:L;
# 本 (HR count) and 防 (ERA) in 3-px letters; salary ($86:C7EB: [d][d]億[d]千万円 in units of 1000万) patched to
# "ddd0M" like the bonus amounts: 千 -> M (digit-font style), 万 円 blank.
INFO_GLYPHS = {0xE0: "I", 0xE1: "O", 0xE2: "F", 0xE3: "", 0xEC: "P", 0xEF: "C",
               0xE4: "B", 0xE5: "T", 0xE7: "R", 0xE8: "L", 0xE9: "S", 0xED: ":", 0xCE: "", 0xCF: ""}
INFO_STRINGS = {0x34898: [0xE4, 0xED, 0xE7], 0x348A0: [0xE4, 0xED, 0xE8], 0x348A8: [0xE4, 0xED, 0xE9],
                0x348B0: [0xE5, 0xED, 0xE7], 0x348B8: [0xE5, 0xED, 0xE8]}
TINY = {"H": ["#.#", "#.#", "###", "#.#", "#.#"], "R": ["##.", "#.#", "##.", "#.#", "#.#"],
        "E": ["###", "#..", "##.", "#..", "###"]}
SALARY_AT, SALARY_END = 0x347ED, 0x3483C   # $86:C7ED (after PHX PHY) .. the PLY PLX RTS
SALARY_OLD = bytes.fromhex("bd 05 00 29 ff 00 85 00 22 b7 dd 87")
SALARY_NEW = bytes.fromhex(
    "bd 05 00 29 ff 00 85 00 22 b7 dd 87"       # A = salary byte -> digits
    "a5 02 aa a5 04 20 3f c8 c8 c8"              # hundreds (blank if 0)
    "a5 02 05 04 aa a5 06 20 3f c8 c8 c8"        # tens
    "a5 08 20 4c c8 c8 c8"                       # ones
    "a9 00 00 20 4c c8 c8 c8"                    # 0
    "bb a9 60 c8 85 88 a9 86 00 85 8a 22 4d a0 8a")   # string $86:C860 (千万円 -> "M  ")


def tiny_cell(text):
    """Two 3-px letters, rows doubled (10 px), as a 16-row cell."""
    rows = ["." * 8 for _ in range(16)]
    for y in range(10):
        rows[y + 3] = (TINY[text[0]][y // 2] + "." + TINY[text[1]][y // 2]).ljust(8, ".")
    return tuple(rows)


def info_glyphs(b):
    for t, ch in INFO_GLYPHS.items():
        put_cell(b, t, cells(ch)[0] if ch else tuple("." * 8 for _ in range(16)))
    put_cell(b, 0xE6, tiny_cell("HR"), dy=0)
    put_cell(b, 0xEE, tiny_cell("ER"), dy=0)
    ink = {(x, y + 1) for y, row in enumerate(M_GLYPH) for x, p in enumerate(row) if p == "#"}
    for half in (0, 1):   # 千 -> M, ink 3 and shadow 1 as the digits
        off = (0xAF + 16 * half) * 16
        for y in range(8):
            lo = hi = 0
            for x in range(8):
                Y = 8 * half + y
                v = 3 if (x, Y) in ink else 1 if {(x - 1, Y), (x, Y - 1), (x - 1, Y - 1)} & ink else 0
                lo |= (v & 1) << (7 - x)
                hi |= (v >> 1) << (7 - x)
            b[off + 2 * y], b[off + 2 * y + 1] = lo, hi


def patch_info(rom, orig):
    assert orig[SALARY_AT:SALARY_AT + len(SALARY_OLD)] == SALARY_OLD
    assert len(SALARY_NEW) <= SALARY_END - SALARY_AT
    rom[SALARY_AT:SALARY_END] = SALARY_NEW + b"\xea" * (SALARY_END - SALARY_AT - len(SALARY_NEW))
    for at, tiles in INFO_STRINGS.items():
        assert orig[at + 2 * len(tiles):at + 2 * len(tiles) + 2] == b"\xff\xff"
        rom[at:at + 2 * len(tiles)] = b"".join((0x2000 | t).to_bytes(2, "little") for t in tiles)


# Bonus screen BG1 (tiles LZ 0x22D61B = FA_LOGO's block, tile t at t*32; map = metatiles 4x4, index raw 0x27B44E,
# defs LZ 0x2739D5 stored without the priority bit). Header ボーナス rows 1-2 cols 11-20 (fill 7, outline 15 on 13),
# 合計 rows 18-19 cols 4-7 (ink 1 on 13), owner's bubble rows 22-25 (ink 15 on 14): its Japanese shares glyph tiles
# between the lines, so its metatiles get private copies and each English cell a tile of its own from BONUS_POOL
# (the Japanese glyph tiles); the amounts (BG3) sit at cols 18-27 (line 1) and 14-23 (line 2).
BONUS_DEFS, BONUS_INDEX = 0x2739D5, 0x27B44E
BONUS_POOL = [0xD1, 0xD2, 0xD3, 0xD4, 0xD5, 0xD7, 0xD8, 0xD9, 0xDA, 0xDD, 0xDE, 0xDF, 0xE0, 0xE1, 0xE2, 0xE3, 0xE4,
              0xE5, 0xE6, 0xE7, 0xE8, 0xE9, 0xEA, 0xEB, 0xEC, 0xED, 0xEE, 0xEF, 0xF0, 0xF1, 0xF2, 0xF3, 0xF4, 0xF5,
              0xF6, 0xF7, 0xF8, 0xF9]
BUBBLE_BLANK = 0xD6
BUBBLE = [(22, 8, 14, "Bonus:"), (22, 28, 2, ""),         # よくやった。ボーナス [amount] だ。
          (24, 8, 10, "Funds now:"), (24, 24, 6, "")]     # 持ち金は [amount] になったぞ。
# (no word after an amount: the M cell's empty right half would leave a gap)
BONUS_HEAD = (1, 11, 20, "BONUS")   # rows 1-2
TOTAL = (18, 4, 7, "TOTAL")         # 合計
raw_edits = {}


def bonus_screen(orig, out):
    meta = Meta(orig, (BONUS_INDEX,), bytearray(decompress(orig, BONUS_DEFS)[0]))
    defs_word = lambda r, c: meta.get(0, r, c)   # noqa: E731
    for r in range(20, 28):
        for c in range(4, 32, 4):
            o, w = meta.own(0, r, c)
            raw_edits[o] = w
    pool, cells_at = list(BONUS_POOL), []
    for row, col, n, text in BUBBLE:
        cs = cells(text) if text else []
        assert len(cs) <= n, text
        for k in range(n):
            for h in (0, 1):
                t = pool.pop(0) if k < len(cs) else BUBBLE_BLANK
                meta.set(0, row + h, col + k, t)
                if k < len(cs):
                    cells_at.append((t, cs[k], h))
    # header row 2 (y 16-23) has tile $B7 twice (cols 14-15): the second gets its own tile
    spare = pool.pop(0)
    meta.set(0, 2, 15, spare)
    head = meta.rect(0, 0, BONUS_HEAD[1], 2, BONUS_HEAD[2])
    total = meta.rect(0, TOTAL[0], TOTAL[1], TOTAL[0] + 1, TOTAL[2])

    def fn(b):
        b[spare * 32:spare * 32 + 32] = b[0xB7 * 32:0xB7 * 32 + 32]
        gfxtext.BPP = 4
        for t, cell, h in cells_at:   # bubble cells: ink 15 on 14
            for y in range(8):
                for x in range(8):
                    Y = 8 * h + y + 1
                    on = 0 <= Y < 16 and cell[Y][x] == "#"
                    gfxtext._put(b, t * 32, x, y, 15 if on else 14)
        where, img = picture(b, head)   # header: 3 rows, text below the top row (its tile is mirrored)
        for y in range(6, 24):
            for x in range(len(img[0])):
                if img[y][x] in (7, 15):
                    img[y][x] = 13
        m = tall_mask(BONUS_HEAD[3])
        x0, y0 = (len(img[0]) - len(m[0])) // 2, 9
        ink = {(x0 + x, y0 + y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
        for x, y in ink:
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if (x + dx, y + dy) not in ink and y + dy >= 8:
                        img[y + dy][x + dx] = 15
        for x, y in ink:
            img[y][x] = 7
        put_picture(b, where, img)
        where, img = picture(b, total)
        for y in range(16):
            for x in range(len(img[0])):
                if img[y][x] in (1, 14):   # 合計's ink and its highlights
                    img[y][x] = 13
        m = tall_mask(TOTAL[3], bold=False)   # Spleen is too wide for the 4 cells
        x0 = (len(img[0]) - len(m[0])) // 2
        for y, row in enumerate(m):
            for x, p in enumerate(row):
                if p == "#":
                    img[y + 2][x0 + x] = 1
        put_picture(b, where, img)
    out.setdefault(FA_LOGO, []).append(fn)

    def defs(b):
        b[:] = meta.defs
    out.setdefault(BONUS_DEFS, []).append(defs)


# Player pick headers (BG1 4bpp tiles LZ 0x2563A3, defs LZ 0x267DB5): index 0x27C5CE 獲得選手を選んで下さい
# (２人まで選べます), index 0x27C64E 〜したい選手を選んで下さい (release). Interior map rows 1-4 cols 2-23, ink 4 shadow 1
# on 0. The two share glyph tiles: the Japanese glyph tiles of both are one pool, one tile per inked cell, the other
# cells get blank tile 0. (map row of the line's top, text) per index.
PICK_TILES, PICK_DEFS, PICK_INDEX = 0x2563A3, 0x267DB5, (0x27C5CE, 0x27C64E)
PICK_LINES = [[(1, "Pick players to sign"), (3, "(up to 2)")], [(2, "Players to release")]]


def pick_header(orig, out):
    meta = Meta(orig, PICK_INDEX, bytearray(decompress(orig, PICK_DEFS)[0]))
    inside = [(s, r, c) for s in (0, 1) for r in range(1, 5) for c in range(2, 24)]
    at = {meta._at(s, r, c) for s, r, c in inside}
    tile = lambda o: int.from_bytes(meta.defs[o:o + 2], "little") & 0x3FF   # noqa: E731
    outside = {tile(o) for o in range(0, len(meta.defs), 2) if o not in at}
    pool = sorted({tile(o) for o in at} - outside - {0})
    masks, cells_on = [[], []], set()
    for s, lines in enumerate(PICK_LINES):
        for row, text in lines:
            m = gfxtext.text_mask(text, bold=False)
            x0, y0 = 16 + (176 - len(m[0])) // 2, 8 * row + 1
            masks[s].append((x0, y0, m))
            for c in range(x0 // 8, (x0 + len(m[0])) // 8 + 1):
                cells_on |= {(s, row, c), (s, row + 1, c)}
    assert len(cells_on) <= len(pool), (len(cells_on), len(pool))
    for s, r, c in inside:
        meta.set(s, r, c, pool.pop(0) if (s, r, c) in cells_on else 0)
        meta.defs[meta._at(s, r, c) + 1] &= 0x3F   # no flips
    rects = [meta.rect(s, 1, 2, 4, 23) for s in (0, 1)]

    def fn(b):
        for t in {e & 0x3FF for rect in rects for row in rect for e in row} - {0}:
            b[t * 32:t * 32 + 32] = bytes(32)
        for rect, ms in zip(rects, masks):
            where, img = picture(b, rect)
            ink = {(x0 + x - 16, y0 + y - 8) for x0, y0, m in ms
                   for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
            for y in range(len(img)):
                for x in range(len(img[0])):
                    img[y][x] = 4 if (x, y) in ink else 1 if {(x - 1, y), (x, y - 1), (x - 1, y - 1)} & ink else 0
            put_picture(b, {k: v for k, v in where.items() if v[0]}, img)   # tile 0 stays blank
    out.setdefault(PICK_TILES, []).append(fn)
    out.setdefault(PICK_DEFS, []).append(lambda b: b.__setitem__(slice(None), meta.defs))


# Negotiation screen. Amounts ($86:DDD5: A in units of 1000万, Y map position, $A6 palette; 8 cells
# [d][d]億[d]000 + tile $1E2) patched to "ddd0M" right-aligned in the same 8 cells, M = DIGITS tile $14C as an 8x16
# cell (money_glyph); 0 keeps the original zero path. 今シーズン (salary) is DIGITS tiles $44-$49 over $54-$59.
# Plates (BG1 4bpp tiles LZ 0x26EF19, 4x4 metatile defs LZ 0x27AECC, ink 3 shadow 8 on 0): 契約金 cols 8-13 = tiles
# $21-$26/$29-$2E (metatiles 17, 18), 残り持ち金 cols 8-15 = $33-$38/$39-$3E + 金 $25 $26/$2D $2E (metatiles 22, 23).
# 金 goes to FUNDS LEFT; plate 1's copy (metatile 18) becomes blank tile 0.
NEG_AT, NEG_END = 0x35DD5, 0x35E49
NEG_OLD = bytes.fromhex("c9 00 00 d0 03 4c 49 de 85 00 22 b7 dd 87")
NEG_NEW = bytes.fromhex(
    "c9 00 00 d0 03 4c 49 de 85 00 22 b7 dd 87"     # 0 -> zero path; digits -> $02 $04 $06 $08
    "c8 c8 c8 c8 c8 c8"                             # 3 blank cells
    "a5 04 20 61 de c8 c8"                          # hundreds (blank if 0)
    "a5 04 aa a5 06 20 5c de c8 c8"                 # tens (blank if nothing before)
    "a5 08 20 71 de c8 c8"                          # ones
    "a9 00 00 20 71 de c8 c8"                       # 0
    "a5 a6 29 00 1c 09 4c 21 22 94 9f 8a"           # M
    "98 18 69 02 00 a8 6b")                         # Y += 2, RTL
NEG_TILES, NEG_DEFS = 0x26EF19, 0x27AECC
NEG_PLATES = [("BONUS", [[0x21, 0x22, 0x23, 0x24], [0x29, 0x2A, 0x2B, 0x2C]]),
              ("FUNDS LEFT", [[0x33, 0x34, 0x35, 0x36, 0x37, 0x38, 0x25, 0x26],
                              [0x39, 0x3A, 0x3B, 0x3C, 0x3D, 0x3E, 0x2D, 0x2E]])]


# Prompt N回目の提示額を決めて下さい ($86:DD4D: string $86:DD6E of 16x16 cells at map row 2 col 2, DIGITS tiles
# $160-$16F/$180-$183 over $170-$17F/$190-$193; the offer number drawn at string start + 4 bytes): relocated as 8x16
# cells "Offer N: Name your amount", the number moved to col 8 (ADC #imm at 0x35D60).
PROMPT_CALL, PROMPT_ADC = 0x35D5A, 0x35D60
PROMPT = ("Offer", ": Name your amount")
PROMPT_TILES = list(range(0x20, 0x30)) + list(range(0x40, 0x44))   # DIGITS-relative top tiles
PROMPT_BLANK = 0x21CE


def prompt_cells():
    """[(DIGITS-relative tile, cell)] for the distinct non-blank cells of the prompt, and the map words."""
    blank = tuple("." * 8 for _ in range(16))
    seen, words = {}, []
    for k, text in enumerate(PROMPT):
        if k:
            words += [PROMPT_BLANK] * 2   # tens (blank) and ones of the offer number go here
        for cell in (cells(ch)[0] for ch in text):   # one cell per letter: repeated letters share a tile
            if cell == blank:
                words.append(PROMPT_BLANK)
                continue
            if cell not in seen:
                seen[cell] = PROMPT_TILES[len(seen)]
            words.append(0x3000 | (0x140 + seen[cell]))
    return [(t, c) for c, t in seen.items()], words


def prompt_string(orig):
    assert orig[PROMPT_ADC:PROMPT_ADC + 3] == bytes.fromhex("69 04 00")
    words = prompt_cells()[1]
    return b"".join(w.to_bytes(2, "little") for w in words) + b"\xff\xff"


def prompt_glyphs(b):
    for t, cell in prompt_cells()[0]:
        put_cell(b, t, cell, dy=0)


def patch_negotiation(rom, orig):
    assert orig[NEG_AT:NEG_AT + len(NEG_OLD)] == NEG_OLD and orig[NEG_END - 1] == 0x6B
    assert len(NEG_NEW) <= NEG_END - NEG_AT
    rom[NEG_AT:NEG_END] = NEG_NEW + b"\xea" * (NEG_END - NEG_AT - len(NEG_NEW))
    rom[PROMPT_ADC + 1] = 2 * (len(PROMPT[0]) + 1)   # the ones digit's cell


def salary_label(b):
    for k, cell in enumerate(cells("Salary")):
        put_cell(b, 0x44 + k, cell, dy=0)


def neg_plates(b):
    for text, rows in NEG_PLATES:
        rect = [[0x2000 | t for t in row] for row in rows]
        where, img = picture(b, rect)
        m = tall_mask(text)
        ink = {(x, y + 2) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
        for y in range(16):
            for x in range(len(img[0])):
                img[y][x] = 3 if (x, y) in ink else 8 if {(x - 1, y), (x, y - 1), (x - 1, y - 1)} & ink else 0
        put_picture(b, where, img)


def neg_defs(b):
    for i in range(16):   # metatile 18: plate 1's 金 -> blank
        o = 18 * 32 + 2 * i
        if b[o] in (0x25, 0x26, 0x2D, 0x2E):
            b[o] = 0


def edits(orig):
    """{lz src: [fn]} for the sheets and the bonus screen."""
    out = {FONT: [font], FA_SHEET: [fa_labels, awards, info_glyphs], DIGITS: [money_glyph, salary_label, prompt_glyphs],
           NEG_TILES: [neg_plates], NEG_DEFS: [neg_defs]}
    bonus_screen(orig, out)
    pick_header(orig, out)
    return out


def apply(rom, orig, space):
    """Write the scripts: replies in place (bank $86, LDA #imm pointers), the rest in free space."""
    patch_money(rom, orig)
    patch_info(rom, orig)
    patch_negotiation(rom, orig)
    for o, w in raw_edits.items():   # metatile index entries (bonus screen)
        rom[o:o + len(w)] = w
    for call, data in [*zip(AWARD_CALLS, award_strings(orig)), (PROMPT_CALL, prompt_string(orig))]:
        a = space.take(len(data))
        rom[a:a + len(data)] = data
        assert rom[call - 10] == 0xA9 and rom[call - 5:call - 2] == b"\xa9\x86\x00"
        rom[call - 9:call - 7] = (0x8000 | a & 0x7FFF).to_bytes(2, "little")
        rom[call - 4] = 0x80 | a >> 15
    sc = scripts()
    at = {}
    lo, hi = REPLIES
    pos = lo
    for off in sorted(o for p, n, o in sf5_script.entries(orig) if n == 2):
        at[off] = pos
        pos += len(sc[off])
    assert pos <= hi, f"replies: {pos - hi} bytes over"
    rom[lo:hi] = b"\xff" * (hi - lo)
    for off, data in sc.items():
        if off not in at:
            at[off] = space.take(len(data))
        rom[at[off]:at[off] + len(data)] = data
    for p, n, off in sf5_script.entries(orig):
        a = at[off]
        rom[p:p + 2] = (0x8000 | a & 0x7FFF).to_bytes(2, "little")
        if n == 3:
            rom[p + 2] = 0x80 | a >> 15
        else:
            assert a >> 15 == off >> 15, f"{off:#x}: LDA #imm script must stay in its bank"
