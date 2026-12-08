"""SF2 post-game newspaper: a 512x320 page scrolled with the d-pad (docs/re/sf2.md "Post-game newspaper").

BG1: tiles LZ PAGE_TILES (block tile k = VRAM tile $2C + k), 64x64 map from metatiles (index lists PAGE_IDX, one per
32x32 screen: TL TR BL BR; defs LZ PAGE_DEFS hold block tile numbers). Paper = colour 1 (blank tile PAPER), ink 15.
Labels are redrawn by relabel(): every tile only label cells use is a pool tile; each label cell starts from its
original pixels with the label's glyph colours turned to its background, then gets the English; changed cells take
pool tiles (identical results share one), cells that end up as blank paper take PAPER.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import gfxtext
import namefont
from famlz import decompress

PAGE_TILES, PAGE_DEFS = 0x0C9FCE, 0x0F6515
PAGE_IDX = (0x0FA85A, 0x0FA8DA, 0x0FA95A, 0x0FA9DA)
PAPER = 0x13
DATA = 0x1F8000   # bank $3F: QUOTES at $3F:8000, NAMES at $3F:8300 (build_sf2 keeps relocated LZ blocks below)

# BG3 text: page tiles $00-$5F come from the paper's font (LZ $0E:F0DD: ASCII punctuation, digits, A-Z at their
# ASCII codes), so English is plain ASCII. Captions keep the game's (code, mark) pairs with mark 0.

# $01:FB96 captions: $04:EA08 + type*128 + variant*64 ($010E bit 6), 2 lines of 16 (code, mark) pairs (each line
# is written in two pieces across the screen seam, line 2 one cell to the right).
CAPTIONS = 0x26A08
CAPTION_TEXT = [   # [type][variant] = (line 1, line 2), <= 16 each
    [("WHAT A JOLT!", "TEAM IN SHOCK!!"),           # ハッとした!そして グッときた! / これにはナインもびっくりだ!!
     ("AWE-AWE-AWESOME!", "AS IF SCRIPTED!")],      # スバ!スバ!!スバラシイ!!!! / まるでシナリオがあったかのよう!
    [("WHY, OH WHY?!", "JUST AWFUL, NO?"),          # まったく なんでこうなるの?! / あまりにもヒドイんでない?
     ("WHY DO WE LOSE?", "CHIN UP! FIGHT!!")],      # どうしてこんなに まけちゃうの? / クサルなガンバレ!ガムシャラだ!
    [("WE DID IT!!", "AT LONG LAST!!"),             # ヤッタ!ついにやりました!! / みんな このときをまっていた!
     ("A SERIES LEGEND!", "EPIC YEAR AGAIN!")],     # にほんシリーズに でんせつが!! / ことしもゲキテキ!ドキュメント!
    [("FRESH SMILES", "AFTER THE WIN!"),            # しょうりのあとの さわやかな / ナインたちの えがおがステキ!
     ("KEEP IT ROLLING!", "TEAM IS PLEASED!")],     # このちょうしをくずしたくないネ! / ナインもそこそこ ごまんぞく!
    [("UNSTOPPABLE!!", "A HURRICANE!!"),            # もうだれにもとめられない!! / まるでハリケーンのようだ!!
     ("TEXTBOOK GAME!", "TEAM OVERJOYED!")],        # きょうはベストのしあいはこび! / ナインもけっかに ウッハウハ!
    [("TEARS NOW...", "WE'LL GET EVEN!!"),          # なみだは こころのあせだ! / このカリは かならずかえすぞ!!
     ("UPS AND DOWNS!", "HOMER TOMORROW!")],        # じんせいらくありゃ くもあるさ! / ガンバりゃ あしたはホームラン!
]

# $01:FAF5 manager's quote, rewritten: 4 lines x 8 cells from QUOTES + set*384 + type*64 + variant*32 to page rows
# 20-23, cols 47-54 (right of the face). set 1 = the team whose $04:FBCC pointer is $FD10 (Giants, Nagashima-speak).
QUOTE_TEXT = [
    [  # everyone else ($04:FBF0)
        [["IT'S ALL", "ABOUT", "FIGHTING", "SPIRIT!"],     # なにごとも / キアイだよ!
         ["YES!", "THIS IS", "REAL", "BASEBALL"]],         # よし!これぞ / やきゅう!!
        [["I'M", "STUNNED.", "WHAT CAN", "I SAY?"],        # あきれたよ! / なにもいえん
         ["......", "IT'S NO", "GOOD!"]],                  # ...... / .あかんわ!
        [["JAPAN'S", "BEST...", "WHAT A", "PHRASE!"],      # ニホンイチ / いいことばだ
         ["TEARS!", "I CAN'T", "SEE A", "THING!"]],        # なみだで / なにもみえん
        [["WELL,", "THAT'S", "ABOUT", "RIGHT."],           # まあ こんな / もんだろう
         ["GOOD", "PRACTICE", "FOR US."]],                 # れんしゅうに / なったな
        [["GAHAHAHA", "HA! WHAT", "A HOOT!"],              # ガハハハハ! / ゆかいゆかい
         ["HUH?", "OVER", "ALREADY?"]],                    # あれ? / もうおわり?
        [["THIS IS", "HOPELESS"],                          # だめだこりゃ
         ["WHO KNEW", "IT'D GO", "LIKE", "THAT..."]],      # あそこで / ああなるとは
    ],
    [  # Giants ($04:FD10)
        [["SPIRITS!", "THAT'S", "IT, YOU", "KNOW."],       # スピリッツ! / これですねー
         ["BASEBALL", "IS NICE,", "YOU KNOW"]],            # ナイスですね / ベースボール
        [["IT WAS,", "SO TO", "SPEAK,", "A LOSS."],        # いわゆるー / まけですねー
         ["NO", "COMMENT,", "REALLY."]],                   # コメントは / ないですねー
        [["FOREVER", "AND EVER", "IMMORTAL"],              # えいえんに / ふめつです!
         ["THE", "GIANTS", "ARE", "IMMORTAL"]],            # きょじんは / ふめつです!
        [["GOOD", "STUFF,", "BASEBALL"],                   # いいですねー / ベースボール
         ["IT'S,", "SO TO", "SPEAK,", "ONE..."]],          # いわゆるー / ひとつのー
        [["SO TO", "SPEAK,", "AN EASY", "GAME"],           # いわゆるー / らくなしあい
         ["TODAY, I", "GOT ALL", "FIRED UP"]],             # きょうはねー / もえましたー
        [["WELL...", "SO TO", "SPEAK...", "HMM."],         # そうですねー / いわゆるーん
         ["MY HUNCH", "WAS, UH,", "OFF."]],                # カンがねー / はずれました
    ],
]

# $01:FB67 manager's name, rewritten: 12 codes from NAMES + id*12 to page row 25, cols 43-54 (right-aligned; the BG1
# label かんとくの一言 after it is blanked).
NAME_TEXT = ["MORI", "NOMURA", "TAKAGI", "YAMAMOTO", "NOMURA", "SUZUKI", "NAGASHIMA", "KONDO", "YAGISAWA", "DOI",
             "MORI", "OSAWA", "NAKAMURA", "NEMOTO", "MASAYAN", "HIDEBO", "OHAYASHI", "SHIMASHIMA"]

QUOTE_CODE = " ".join([            # $01:FAF5, X/Y 16-bit, ends M 8-bit like the original
    "c2 20", "a6 5e", "bd 1a 00", "29 ff 00", "0a", "aa",   # REP #$20; team = $1A,x (LDX $5E); *2 -> X
    "bf cc fb 04", "64 00",                                 # LDA $04FBCC,x (quote set pointer); STZ $00
    "c9 10 fd", "d0 05", "a9 80 01", "85 00",               # CMP #$FD10; BNE +5; $00 = 384 (set 1)
    "ad 0e 01", "29 80 00", "f0 03", "a9 20 00",            # A = $010E bit 7 ? 32 : 0
    "18", "65 00", "85 00",                                 # $00 += A
    "a5 5c", "29 ff 00", "0a 0a 0a 0a 0a 0a",               # type * 64
    "18", "65 00", "aa", "a0 00 00",                        # X = $00 + type*64; Y = 0
    # loop:
    "e2 20", "bf 00 80 3f", "99 1e dd",                     # SEP #$20; LDA $3F8000,x; STA $DD1E,y
    "a9 20", "99 1f dd", "c2 20",                           # attribute $20; REP #$20
    "e8", "c8 c8", "98", "29 0f 00", "d0 06",               # X++; Y += 2; 8 cells done?
    "98", "18", "69 30 00", "a8",                           # Y += $30: next row
    "c0 00 01", "d0 dc",                                    # CPY #$0100; BNE loop (-36)
    "e2 20", "60",
])
NAME_CODE = " ".join([             # $01:FB67
    "a6 5e", "a9 00", "eb", "bd 1a 00",                     # C = manager id
    "c2 20", "0a", "85 00", "0a", "18", "65 00", "0a", "aa", "e2 20",   # X = id * 12
    "a0 00 00",
    # loop:
    "bf 00 83 3f", "99 56 de", "a9 20", "99 57 de",          # LDA $3F8300,x; STA $DE56,y; attribute $20
    "e8", "c8 c8", "c0 18 00", "d0 ec", "60",               # 12 cells; BNE loop (-20)
])
NONE_CODE = " ".join(f"a2 {ord(c):02x} 20 8e {0xE2 + 2 * k:02x} db" for k, c in enumerate("NONE")) + " 60"

# (file offset, original length or hex, new hex, why)
CODE = [
    (0x00FAF5, 0xFB67 - 0xFAF5, QUOTE_CODE, "$01:FAF5 quote: 4 lines x 8 codes from $3F:8000"),
    (0x00FB67, 0xFB96 - 0xFB67, NAME_CODE, "$01:FB67 manager name: 12 codes from $3F:8300"),
    (0x00F58B, "a25b208ee2db", "4ce0fdeaeaea", "$01:F58B no password: なし -> JMP $FDE0"),
    (0x00FDE0, "ff" * 25, NONE_CODE, "$01:FDE0 (free): NONE -> $DBE2/4/6/8, RTS"),
]


class L:
    """A label: page cells rows r0-r1, cols c0-c1; style big (Spleen 8x16), mast (bold, twice as tall) or small
    (name font, lines split on '|', 8 px each); erase = glyph colours turned to bg; fill/outline for the text."""
    def __init__(self, rect, text, style="small", align="l", erase=(15,), bg=1, fill=15, outline=None, dx=0, dy=0):
        self.rect, self.text, self.style, self.align = rect, text, style, align
        self.erase, self.bg, self.fill, self.outline, self.dx, self.dy = erase, bg, fill, outline, dx, dy

    def cells(self):
        r0, r1, c0, c1 = self.rect
        return [(R, C) for R in range(r0, r1 + 1) for C in range(c0, c1 + 1)]


LABELS = [
    # fixed labels on paper
    L((11, 12, 10, 15), "WIN", "big"),                  # 勝投手
    L((14, 15, 10, 15), "LOSS", "big"),                 # 敗投手
    L((17, 18, 10, 15), "SAVE", "big"),                 # セーブ
    L((21, 22, 10, 17), "TODAY'S|HOME RUNS"),           # *今日の / 本塁打 *
    L((11, 12, 51, 51), "W", "big", "c"),               # 勝
    L((11, 12, 54, 54), "L", "big", "c"),               # 敗
    L((15, 15, 42, 49), "PASSWORD", dx=3),              # パスワード (col 42 holds the box frame)
    L((28, 29, 42, 44), "AB", align="c"),               # 打数
    L((28, 29, 46, 47), "H", align="c"),                # 安打
    L((28, 29, 48, 51), "AVG", align="c"),              # 打率
    L((28, 29, 52, 53), "HR", align="c"),               # 本
    L((28, 29, 54, 55), "SO", align="c"),               # 三振
    L((8, 8, 15, 18), "LUCKY", align="c"),              # 大安吉日 (fortune box under ○月△日)
    L((38, 38, 4, 7), "SEE YA!", align="c"),            # また明日 (bottom border)
    L((25, 25, 48, 54), " "),                           # かんとくの一言: the BG3 name line now says it all
    L((37, 37, 33, 34), "MIN", dx=2),                   # 分* (the * moves to col 35 in edits())
    L((37, 37, 41, 43), "FANS", dx=2),                  # 人*
    # parody ad on orange 4: ヤワな オトコは足を出すな / logo ヨルピピール (white 2, light blue 6, dark blue A)
    L((7, 7, 2, 13), "NO LEGS FOR WIMPS!", align="c", erase=(15, 3), bg=4),
    L((8, 9, 2, 13), "YORUPIPIRU", "mast", "c", erase=(2, 6, 0xA), bg=4, fill=2, outline=0xA),
    L((12, 13, 2, 8), "BALL KID", align="c", erase=(2,), bg=3, fill=2),   # 野球くん (comic title, red box)
    # masthead ナムコットスポーツ: white letters outlined red on blue
    L((1, 4, 3, 18), "NAMCOT SPORTS", "mast", "c", erase=(2, 3), bg=8, fill=2, outline=3),
]


class Page:
    def __init__(self, rom):
        import struct
        self.defs = bytearray(decompress(rom, PAGE_DEFS)[0])
        self.idx = [struct.unpack("<64H", rom[o:o + 128]) for o in PAGE_IDX]
        self.uses = {}
        for lst in self.idx:
            for mt in lst:
                self.uses[mt] = self.uses.get(mt, 0) + 1

    def _mt(self, R, C):
        return self.idx[(C // 32) + (R // 32) * 2][((R % 32) // 4) * 8 + (C % 32) // 4]

    def _at(self, R, C):
        return self._mt(R, C) * 32 + ((R % 4) * 4 + C % 4) * 2

    def raw(self, R, C):
        o = self._at(R, C)
        return self.defs[o] | self.defs[o + 1] << 8

    def get(self, R, C):
        return self.raw(R, C) & 0x3FF

    def set(self, R, C, tile):
        if self.get(R, C) == tile:
            return
        assert self.uses[self._mt(R, C)] == 1, f"cell {R},{C}: metatile {self._mt(R, C):#x} is shared"
        o = self._at(R, C)
        # keep palette + priority, drop the H/V flips the original pieces may have used
        self.defs[o:o + 2] = ((self.defs[o] | self.defs[o + 1] << 8) & 0x3C00 | tile).to_bytes(2, "little")

    def cells(self):
        return [(R, C) for R in range(64) for C in range(64)]


def _small(lines):
    """name-font lines -> {(x, y)}, width, height (8 px per line, 6 px glyphs from y 1)."""
    px, w = set(), 0
    for n, line in enumerate(lines):
        x = 0
        for ch in line:
            g = namefont.GLYPHS[ch]
            for y, row in enumerate(g[:6]):
                for dx, p in enumerate(row):
                    if p == "#":
                        px.add((x + dx, n * 8 + 1 + y))
            x += len(g[0]) + 1
        w = max(w, x - 1)
    return px, w, 8 * len(lines)


def _mask(text, bold, tall):
    m = gfxtext.text_mask(text, bold=bold)
    px = {(x, y * tall + k) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#" for k in range(tall)}
    return px, len(m[0]), len(m) * tall


def render(lab):
    """{(x, y) rect-relative: colour}."""
    r0, r1, c0, c1 = lab.rect
    W, H = (c1 - c0 + 1) * 8, (r1 - r0 + 1) * 8
    if lab.style == "small":
        px, w, h = _small(lab.text.split("|"))
    else:
        px, w, h = _mask(lab.text, False, 1)
    pad = 1 if lab.outline is not None else 0
    assert w + 2 * pad <= W and h + 2 * pad <= H, (lab.text, w, W, h, H)
    x0 = {"l": 0, "c": (W - w) // 2, "r": W - w}[lab.align] + lab.dx
    y0 = (H - h + 1) // 2 + lab.dy
    img = {}
    if pad:
        for x, y in px:
            for a in (-1, 0, 1):
                for b in (-1, 0, 1):
                    img[x + x0 + a, y + y0 + b] = lab.outline
    for x, y in px:
        img[x + x0, y + y0] = lab.fill
    return img


def relabel(page, blk, labels):
    """Map + tile edits for labels on the page (blk: the decompressed tile block, edited in place)."""
    inside = {cell for lab in labels for cell in lab.cells()}
    used_out = {page.get(R, C) for R, C in page.cells() if (R, C) not in inside}
    orig = bytes(blk)
    pool = sorted({page.get(R, C) for R, C in inside} - used_out - {PAPER})
    paper = orig[PAPER * 32:PAPER * 32 + 32]
    made, plan = {}, []
    for lab in labels:
        img = render(lab)
        r0, _, c0, _ = lab.rect
        for R, C in lab.cells():
            e = page.raw(R, C)
            src, hf, vf = (e & 0x3FF) * 32, e >> 14 & 1, e >> 15
            cell = bytearray(32)
            for y in range(8):
                for x in range(8):
                    gfxtext._put(cell, 0, x, y, gfxtext._get(orig, src, 7 - x if hf else x, 7 - y if vf else y))
            for y in range(8):
                for x in range(8):
                    if gfxtext._get(cell, 0, x, y) in lab.erase:
                        gfxtext._put(cell, 0, x, y, lab.bg)
                    v = img.get(((C - c0) * 8 + x, (R - r0) * 8 + y))
                    if v is not None:
                        gfxtext._put(cell, 0, x, y, v)
            plan.append((R, C, bytes(cell)))
    for R, C, cell in plan:
        if cell == paper:
            page.set(R, C, PAPER)
            continue
        if cell not in made:
            assert pool, "page labels: out of tiles"
            made[cell] = pool.pop(0)
            blk[made[cell] * 32:made[cell] * 32 + 32] = cell
        page.set(R, C, made[cell])
    return pool


def _codes(s, n, align="l"):
    assert len(s) <= n and all(c == " " or 0x21 <= ord(c) <= 0x5A for c in s), s
    return (s.ljust(n) if align == "l" else s.rjust(n)).encode()


def raw_edits(orig):
    raw = {}
    for off, old, new, why in CODE:
        new = bytes.fromhex(new)
        if isinstance(old, str):
            assert orig[off:off + len(old) // 2].hex() == old, why
            assert len(new) == len(old) // 2, why
        else:
            assert len(new) <= old, (why, len(new), old)
        raw[off] = new
    cap = b"".join(bytes((c, 0)) for t in CAPTION_TEXT for v in t for line in v for c in _codes(line, 16))
    assert len(cap) == 12 * 64
    raw[CAPTIONS] = cap
    quotes = b"".join(_codes("".join(_codes(l, 8).decode() for l in v), 32)
                      for s in QUOTE_TEXT for t in s for v in t)
    assert len(quotes) == 2 * 6 * 2 * 32 and all(len(t) == 2 for s in QUOTE_TEXT for t in s)
    names = b"".join(_codes("- " + n, 12, "r") for n in NAME_TEXT)
    raw[DATA] = quotes
    raw[DATA + 0x300] = names
    return raw


def stadium_tiles(b):
    """GAME_FONT block: the paper's stadium names, tiles $D8 + 12*k: 6 x 2 cells (row-major top half, bottom half
    interleaved as the writer at $01:FC38 stores them: column j = tiles 2j (top), 2j+1 (bottom))."""
    for k, name in enumerate(STADIUMS):
        px, w, _ = _small([name])
        assert w <= 48, name
        x0 = (48 - w) // 2
        img = bytearray(12 * 16)
        for x, y in px:   # name font is 6 px tall from y 1: double it to 12 px, rows 2-13 of the 16
            for yy in (2 * (y - 1) + 2, 2 * (y - 1) + 3):
                col, row = (x + x0) // 8, yy // 8
                t = 2 * col + row
                img[t * 16 + (yy % 8) * 2] |= 0x80 >> ((x + x0) % 8)
        first = 0xD8 + 12 * k
        b[first * 16:first * 16 + 12 * 16] = img


STADIUMS = ["JINGU", "MT. ROKKO", "AMERICAN"]   # $2810 = stadium select order (games/sf2/gfx.py STAD_NAMES)


# ---- comic strip 野球くん: 6 LZ blocks ($04:880E, one per result type), BG1 4bpp, page rows 14-37 x cols 2-8,
# block tile k = cell (k // 7, k % 7) -> a 56 x 192 picture. Paper 1, ink 15, red 3.
COMIC_TABLE = 0x2080E
# per block: [(erase rects, draw rect, mode, text, colour)]; rects (x0, y0, x1, y1) inclusive, erase = ink + red ->
# paper. mode h: lines ('|') centred; v: columns ('|') of stacked letters, left to right.
COMICS = {
    0x0D1954: [([(46, 4, 54, 45)], (46, 4, 54, 45), "v", "C'MON!", 15),          # よーしこい!
               ([(2, 51, 20, 64)], (2, 51, 20, 64), "h", "POW!", 3),             # パッ
               ([(34, 147, 54, 155)], (34, 147, 54, 155), "h", "NICE!", 15)],    # ナイス!
    0x0CCD63: [([(46, 4, 54, 44)], (46, 4, 54, 44), "v", "TOSS!", 15),           # すてよう。
               ([(2, 51, 45, 61)], (2, 51, 45, 61), "h", "A WASTE!", 15),        # もったいない。
               ([(23, 147, 54, 156), (35, 157, 54, 163)], (23, 147, 54, 156), "h", "TOSSED!", 15)],  # すてられた…
    0x0CDB32: [([(43, 4, 54, 37)], (43, 4, 54, 37), "v", "GO!!", 15),            # いくぞ!!
               ([(45, 51, 54, 77), (40, 51, 44, 57)], (45, 51, 54, 77), "v", "FOOM", 3),   # ボッ
               ([(38, 99, 54, 142)], (38, 99, 54, 142), "v", "OK?", 15),         # だいじょうぶ?
               ([(1, 147, 16, 190)], (1, 147, 16, 190), "v", "OK!!", 15)],       # だいじょうぶ!!
    0x0D8B15: [([(7, 4, 44, 22)], (7, 4, 44, 22), "h", "MINE!|MINE!", 15),       # オーライ オーライ!
               ([(8, 50, 40, 66)], (8, 53, 40, 66), "h", "BONK!", 3),            # ポコ
               ([(4, 148, 50, 158)], (4, 148, 50, 158), "h", "NO PAIN!", 15)],   # いたくない!
    0x0CE8C9: [([(46, 4, 54, 40)], (46, 4, 54, 40), "v", "YAY!", 15),            # やった!
               ([(44, 51, 54, 93)], (44, 51, 54, 93), "v", "BEST!!", 15),        # ハイスコア!!
               ([(38, 99, 54, 141)], (38, 99, 54, 141), "v", "AH!|DARK!", 15),   # アッ! ていでん!!
               ([(44, 147, 54, 177)], (44, 147, 54, 177), "v", "NIL!", 15)],     # 0点!
    0x0DA117: [([(3, 3, 53, 15)], (3, 3, 53, 15), "h", "FINE PLAY!", 15),        # ファインプレイ!
               ([(18, 52, 42, 66)], (18, 52, 42, 66), "h", "BONK!", 3)],         # ポコ
}
QMARK = [".##.", "#..#", "..#.", ".#..", "....", ".#..", "...."]


def _glyph(ch):
    return QMARK if ch == "?" else namefont.GLYPHS[ch]


def comic(items):
    def px(b, X, Y):
        return (Y // 8) * 7 + X // 8, X % 8, Y % 8

    def fn(b):
        for erase, (x0, y0, x1, y1), mode, text, colour in items:
            for ex0, ey0, ex1, ey1 in erase:
                for Y in range(ey0, ey1 + 1):
                    for X in range(ex0, ex1 + 1):
                        t, x, y = px(b, X, Y)
                        if gfxtext._get(b, t * 32, x, y) in (3, 15):
                            gfxtext._put(b, t * 32, x, y, 1)
            ink = set()
            if mode == "h":
                lines = text.split("|")
                for n, line in enumerate(lines):
                    pts, w, _ = _small([line])
                    ink |= {(x - w // 2, y - 1 + 8 * n) for x, y in pts}
                h = 8 * len(lines) - 2
            else:
                h = 0
                for n, column in enumerate(text.split("|")):
                    y = 0
                    for ch in column:
                        g = _glyph(ch)
                        rows = [i for i, r in enumerate(g) if "#" in r]
                        for i in rows:
                            ink |= {(n * 6 + (5 - len(g[i])) // 2 + dx, y + i - rows[0])
                                    for dx, p in enumerate(g[i]) if p == "#"}
                        y += rows[-1] - rows[0] + 2
                    h = max(h, y - 1)
                ink = {(x - (6 * len(text.split("|")) - 1) // 2, y) for x, y in ink}
            cx, cy = (x0 + x1 + 1) // 2, y0 + (y1 - y0 + 1 - h) // 2
            for x, y in ink:
                X, Y = cx + x, cy + y
                assert x0 <= X <= x1 and y0 <= Y <= y1, (text, X, Y)
                t, px_, py = px(b, X, Y)
                gfxtext._put(b, t * 32, px_, py, colour)
    return fn


# ---- sprites (OBJ, 4bpp, 16x16 sprites; sprite k of a sheet = tiles base + (k%8)*2 + (k//8)*32) ----
def _sprite_tile(k):
    return (k % 8) * 2 + (k // 8) * 32


class Canvas:
    """Pixels of a sprite group: layout = [(x, y, first block tile of the 16x16 sprite)]."""
    def __init__(self, blk, layout):
        self.b, self.at = blk, {}
        for sx, sy, t in layout:
            for q in range(4):
                for y in range(8):
                    for x in range(8):
                        self.at[sx + (q % 2) * 8 + x, sy + (q // 2) * 8 + y] = (t + q % 2 + (q // 2) * 16, x, y)

    def get(self, x, y):
        t, px, py = self.at[x, y]
        return gfxtext._get(self.b, t * 32, px, py)

    def put(self, x, y, c):
        t, px, py = self.at[x, y]
        gfxtext._put(self.b, t * 32, px, py, c)

    def erase(self, colours, keep_min=0):
        """Colours -> transparent; then drop leftover blobs (4-connected, any colour) under keep_min pixels."""
        for x, y in self.at:
            if self.get(x, y) in colours:
                self.put(x, y, 0)
        seen = set()
        for p in self.at:
            if p in seen or not self.get(*p):
                continue
            blob, todo = [], [p]
            seen.add(p)
            while todo:
                q = todo.pop()
                blob.append(q)
                for n in ((q[0] + 1, q[1]), (q[0] - 1, q[1]), (q[0], q[1] + 1), (q[0], q[1] - 1)):
                    if n in self.at and n not in seen and self.get(*n):
                        seen.add(n)
                        todo.append(n)
            if len(blob) < keep_min:
                for q in blob:
                    self.put(*q, 0)


def big_text(text, sx=1.0, sy=1.0, bold=True, shear=0.0):
    """Spleen 8x16 caps, glyphs trimmed to their ink + 1 px gap, scaled (nearest) and sheared (y -= shear*x):
    -> set of (x, y) from (0, 0)."""
    f = gfxtext.bdf()
    cols, rows = [], None
    for ch in text:
        g = f[ch]
        if bold:
            g = ["".join("#" if r[x] == "#" or (x and r[x - 1] == "#") else "." for x in range(len(r))) + r[-1]
                 for r in g]
        used = [x for x in range(len(g[0])) if any(r[x] == "#" for r in g)] or [0, 1, 2]
        for x in range(used[0], used[-1] + 1):
            cols.append([r[x] == "#" for r in g])
        cols.append([False] * 16)
    ys = [y for c in cols for y in range(16) if c[y]]
    y0, y1 = min(ys), max(ys)
    W, H = round(len(cols) * sx), round((y1 - y0 + 1) * sy)
    pts = {(x, y) for x in range(W) for y in range(H) if cols[int(x / sx)][y0 + int(y / sy)]}
    if shear:
        top = round(shear * W)
        pts = {(x, y + top - round(shear * x)) for x, y in pts}
    return pts


def stamp(cv, pts, x0, y0, fill, outline, out_r=1, shadow=None):
    """Draw pts at (x0, y0): shadow = [(dx, dy, colour)] of the outlined shape, then the outline, then the fill."""
    pts = {(x + x0, y + y0) for x, y in pts}
    ring = {(x + a, y + b) for x, y in pts for a in range(-out_r, out_r + 1) for b in range(-out_r, out_r + 1)}
    layers = [({(x + dx, y + dy) for x, y in ring}, c) for dx, dy, c in (shadow or [])] + [(ring, outline), (pts, fill)]
    for group, c in layers:
        for p in group:
            assert p in cv.at, f"pixel {p} outside the sprites"
            cv.put(*p, c)


# Headlines: 6 LZ blocks ($04:885C, one per result type) of 256 tiles at OBJ $100, all shown with the layout below
# (block tile per 16x16 sprite, from the OAM). Letters: fill blue 2 or red 3, white 1 outline, navy 4 shadow; the
# decoration behind uses the other colour, so erasing the letter colours keeps it.
HEAD_LAYOUT = [(0, 32, 46), (0, 48, 100), (0, 64, 138), (0, 80, 192), (0, 96, 226), (16, 16, 10), (16, 32, 64),
               (16, 48, 102), (16, 64, 140), (16, 80, 194), (16, 96, 228), (32, 16, 12), (32, 32, 66), (32, 48, 104),
               (32, 64, 142), (32, 80, 196), (32, 96, 230), (48, 16, 14), (48, 32, 68), (48, 48, 106), (48, 64, 160),
               (48, 80, 198), (48, 96, 232), (64, 16, 32), (64, 32, 70), (64, 48, 108), (64, 64, 162), (64, 80, 200),
               (64, 96, 234), (80, 16, 34), (80, 32, 72), (80, 48, 110), (80, 64, 164), (80, 80, 202), (80, 96, 236),
               (96, 0, 0), (96, 16, 36), (96, 32, 74), (96, 48, 128), (96, 64, 166), (96, 80, 204), (96, 96, 238),
               (112, 0, 2), (112, 16, 38), (112, 32, 76), (112, 48, 130), (112, 64, 168), (112, 80, 206),
               (128, 0, 4), (128, 16, 40), (128, 32, 78), (128, 48, 132), (128, 64, 170), (128, 80, 224),
               (144, 0, 6), (144, 16, 42), (144, 32, 96), (144, 48, 134), (144, 64, 172), (160, 0, 8),
               (160, 16, 44), (160, 32, 98), (160, 48, 136), (160, 64, 174)]
HEAD_TABLE = 0x2085C   # $04:885C: 4 bytes per type (addr, bank, 0), read by $04:8843; HEADLINES is in this order
HEADLINES = {   # block: (text, letter fill, colours to erase)
    0x0D8000: ("WALK-OFF!", 3, (1, 3, 4)),      # サヨナラ!
    0x0D54D7: ("CRUSHED!!", 2, (1, 2, 4)),      # 惨敗!!
    0x0DB676: ("CHAMPS!!", 3, (1, 3, 4)),       # 優勝!!
    0x0DC10D: ("EASY WIN!", 3, (1, 3, 4, 5)),   # かる~くV!!
    0x0D6005: ("BIG WIN!!", 2, (1, 2, 4)),      # 圧勝!!
    0x0D6B29: ("SO CLOSE!", 2, (1, 2, 4)),      # 惜敗!!
}


def headline(text, fill, erase):
    def fn(b):
        cv = Canvas(b, HEAD_LAYOUT)
        cv.erase(erase, keep_min=60)
        pts = big_text(text, 2, 3, shear=0.18)
        w, h = max(x for x, _ in pts) + 1, max(y for _, y in pts) + 1
        stamp(cv, pts, (176 - w) // 2, 16 + (88 - h) // 2, fill, 1, 2, [(3, 3, 4)])
    return fn


# Shouts: LZ $19:9000 = 4 vertical shouts of 64 tiles (s*64), the chosen one copied to OBJ $80; 16 sprites each.
# Orange 13 on white 15 outline, blue 14 / cyan 12 shadow.
SHOUTS_BLOCK = 0x0C9000
SHOUT_POS = [(0, 0), (16, 0), (32, 0), (0, 16), (16, 16), (32, 16), (48, 16), (16, 32), (32, 32), (48, 32),
             (16, 48), (32, 48), (48, 48), (16, 64), (32, 64), (48, 64)]
SHOUTS = [["A BIG", "ONE!!"],                   # 大きいぜ この一戦!!
          ["TITANS", "CLASH!!"],                # 両雄激突!!
          ["HEAR", "OUR", "WAR", "CRY!!"],      # きいたか 雄叫び!!
          ["BIG", "PUNCH!!"]]                   # 決めたぜ 大パンチ!!


def shouts(b):
    for s, lines in enumerate(SHOUTS):
        cv = Canvas(b, [(x, y, s * 64 + _sprite_tile(k)) for k, (x, y) in enumerate(SHOUT_POS)])
        cv.erase(range(1, 16))
        sy = 2 if len(lines) <= 2 else 1.5
        h = max(y for _, y in big_text("A", 1, sy)) + 1
        top = (80 - len(lines) * (h + 4) + 4) // 2
        for i, line in enumerate(lines):
            pts = big_text(line, 1, sy, bold=False)
            w = max(x for x, _ in pts) + 1
            y0 = top + i * (h + 4)
            xs = [x for x in range(64) if all((x, y) in cv.at for y in range(y0 - 1, y0 + h + 2))]
            room = xs[-1] - xs[0] + 1 - 3   # 1 px outline each side + shadow
            if w > room:                    # condense the line to fit
                pts = big_text(line, room / w, sy, bold=False)
                w = max(x for x, _ in pts) + 1
            assert w <= room, (line, w, room)
            stamp(cv, pts, xs[0] + 1 + (xs[-1] - xs[0] + 1 - w - 3) // 2, y0, 13, 15, 1, [(1, 1, 14)])


# ナムスポ (the paper's nickname, bottom right): LZ $0F:DC3C at OBJ $20, 6 x 2 sprites; red 8, white 7 outline.
NAMSPO_BLOCK = 0x07DC3C


def namspo(b):
    cv = Canvas(b, [(16 * (k % 6), 16 * (k // 6), _sprite_tile(k)) for k in range(12)])
    cv.erase(range(1, 16))
    pts = big_text("NAMSPO", 1.5, 2)
    w, h = max(x for x, _ in pts) + 1, max(y for _, y in pts) + 1
    stamp(cv, pts, (96 - w) // 2, (32 - h) // 2, 8, 7, 1)


def edits(orig):
    page = Page(orig)
    blk = bytearray(decompress(orig, PAGE_TILES)[0])
    relabel(page, blk, LABELS)
    page.set(37, 35, page.get(37, 21))   # the "*" after the game's minutes moves right of MIN
    _date(blk)

    def tiles(b):
        b[:] = blk

    def defs(b):
        b[:] = page.defs
    lz = {PAGE_TILES: tiles, PAGE_DEFS: defs, SHOUTS_BLOCK: shouts, NAMSPO_BLOCK: namspo}
    lz.update({src: (headline(*h), [HEAD_TABLE + 4 * k]) for k, (src, h) in enumerate(HEADLINES.items())})
    lz.update({src: (comic(c), [COMIC_TABLE + 4 * k]) for k, (src, c) in enumerate(COMICS.items())})
    return lz, raw_edits(orig)


def _date(blk):
    """○月△日 (twice: top line and the fortune box) -> ○/△: 月 becomes a slash, 日 paper."""
    paper = blk[PAPER * 32:PAPER * 32 + 32]
    slash = bytearray(paper)
    for y in range(7):
        gfxtext._put(slash, 0, 5 - y // 2 + 1, y, 15)
    blk[MONTH * 32:MONTH * 32 + 32] = slash
    blk[DAY * 32:DAY * 32 + 32] = paper


MONTH, DAY = 0x41 - 0x2C, 0x43 - 0x2C
