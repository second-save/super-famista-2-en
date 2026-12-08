"""SF3 newspaper comic strip 野球くん2: 18 strips, one drawn at random on the masthead page.

BG3 2bpp, map cells 0-6 x 0-23 of a 32x32 screen (a 56 x 192 picture, 4 panels of 48 rows). Per strip k: tiles LZ
(3-byte table $03:CC2E), raw metatile defs ($03:CCE2) and an 8x8 metatile index ($03:CD18); the map attribute adds
$2100, so block tile t is BG3 tile $100 + t. Colours: 0 paper, 1 red, 2 black, 3 blue.

Each text item erases the pixels of its colour inside its rects (kept tight: no outlines or frames), then draws the
English in the name font, centred on what it erased. Changed cells get new
tiles (appended to the block) through private metatile copies (defs appended and moved to free space, gfx.BLOBS);
the index is rewritten in place.
"""
from famlz import decompress
from sf2mod import load

_sf2 = load("paper")
namefont, QMARK = _sf2.namefont, _sf2.QMARK
TILES_T, DEFS_T, IDX_T = 0x1CC2E, 0x1CCE2, 0x1CD18
W, H = 56, 192
BLACK, BLUE = 2, 3

# strip: [(erase rects (x0, y0, x1, y1) inclusive, colour, mode, text)]; mode v = columns ('|') of stacked letters,
# left to right; h = lines ('|') centred. Text "" only erases.
COMICS = {
    0: [([(47, 3, 54, 46)], BLACK, "v", "OUT!!"),                     # バッターアウト!!
        ([(47, 51, 54, 94)], BLACK, "v", "OVER!"),                    # ゲームセット!!
        ([(46, 147, 54, 190)], BLACK, "v", "DIZZY")],                 # 立ちくらみ
    1: [([(1, 1, 19, 12)], BLUE, "h", "PING"),                        # カン
        ([(12, 51, 42, 64)], BLUE, "h", "PFF"),                       # パスッ
        ([(1, 99, 19, 110)], BLUE, "h", "TOK"),                       # コン
        ([(12, 147, 42, 158)], BLUE, "h", "THUD")],                   # ボスッ
    2: [([(1, 3, 17, 30)], BLUE, "h", "FLAP|FLAP"),                   # パタパタ
        ([(1, 168, 11, 191)], BLUE, "v", "GOO"),                      # モチ (rice-cake squish)
        ([(45, 174, 54, 191)], BLUE, "", "")],                        # モチ
    3: [([(7, 3, 43, 21)], BLACK, "h", "MINE!|MINE!"),                # オーライ オーライ!
        ([(1, 56, 13, 84)], BLUE, "v", "OH!"),                        # ハッ
        ([(13, 151, 42, 159)], BLACK, "h", "OUT!")],                  # アウト!
    4: [([(14, 1, 36, 12)], BLUE, "h", "WHAM"),                       # バコ
        ([(43, 3, 54, 44)], BLACK, "h", "1ST|AT|BAT"),                # 一打席目
        ([(39, 51, 54, 93)], BLACK, "v", "NOT|MAD!"),                 # おこってないよ!
        ([(14, 99, 36, 110)], BLUE, "h", "WHAM"),                     # ボコ
        ([(43, 99, 54, 140)], BLACK, "h", "2ND|AT|BAT"),              # 二打席目
        ([(39, 147, 54, 189)], BLACK, "v", "NOT|MAD!!")],             # おこってないよ!!
    5: [([(46, 3, 54, 46)], BLACK, "v", "THIS..."),                   # このタマに…
        ([(1, 51, 11, 70)], BLUE, "v", "ZIP"),                        # シュ
        ([(41, 51, 54, 93)], BLACK, "v", "ALL IN"),                   # 命をかける!!
        ([(34, 99, 54, 112)], BLUE, "h", "PING"),                     # カン
        ([(46, 147, 54, 191)], BLACK, "v", "LATER")],                 # 次にする。
    6: [([(7, 3, 44, 21)], BLACK, "h", "MINE!|MINE!"),                # オーライ オーライ!
        ([(1, 52, 15, 82)], BLUE, "v", "SNAP"),                       # パシッ
        ([(46, 60, 51, 82)], BLACK, "v", "NO"),                       # キケン (sign)
        ([(46, 108, 51, 130)], BLACK, "v", "NO"),
        ([(46, 156, 51, 178)], BLACK, "v", "NO")],
    7: [([(44, 3, 54, 46)], BLACK, "v", "GO!!"),                      # いくぞ!!
        ([(43, 52, 54, 84)], BLACK, "v", "GRIP"),                     # ぐぐっ
        ([(1, 116, 12, 143)], BLACK, "v", "SPLT"),                    # ぐちゃ
        ([(46, 147, 54, 191)], BLACK, "v", "UH-OH")],                 # どうしよう…
    8: [([(37, 3, 54, 46)], BLACK, "v", "AH!|STAR"),                  # アッ! ながれぼし
        ([(37, 52, 54, 90)], BLACK, "v", "HR!|HR!|HR!"),              # ホームラン x3
        ([(47, 99, 54, 142)], BLACK, "v", "OUT!!"),                   # バッターアウト!!
        ([(47, 147, 54, 182)], BLACK, "v", "HEH..."),                 # フッ…
        ([(2, 147, 13, 190)], BLACK, "v", "DREAM")],                  # ユメさ…
    9: [([(43, 3, 54, 46)], BLACK, "v", "BEFORE"),                    # 試合まえ
        ([(43, 51, 54, 94)], BLACK, "v", "AFTER"),                    # 試合あと
        ([(43, 99, 54, 142)], BLACK, "v", "BEFORE"),
        ([(43, 147, 54, 190)], BLACK, "v", "AFTER")],
    10: [([(1, 54, 16, 71), (38, 54, 53, 70), (1, 80, 14, 94)], BLACK, "", ""),   # ツヤ ツヤ ツヤ (sparkles stay)
         ([(43, 99, 54, 142)], BLACK, "v", "WIPED"),                  # げっそり
         ([(45, 147, 54, 191)], BLACK, "v", "I SEE"),                 # なるほど…
         ([(1, 156, 11, 191)], BLACK, "v", "AHA")],                   # そうか…
    11: [([(1, 3, 11, 13)], BLACK, "h", "ZIP"),                       # サッ
         ([(34, 116, 52, 131)], BLACK, "h", "PLOP"),                  # ポト
         ([(43, 155, 54, 191)], BLACK, "v", "TING")],                 # キラリ
    12: [([(41, 52, 54, 95)], BLUE, "v", "GULP"),                     # ゴクリ…
         ([(1, 99, 17, 109)], BLACK, "h", "OH!"),                     # はっ
         ([(41, 147, 54, 188)], BLUE, "v", "GULP")],                  # ゴクリ
    13: [([(37, 3, 53, 101), (20, 37, 36, 125), (2, 95, 18, 190)], BLACK, "h",
          "BALL KID 2|IS TAKING|A BREAK|WHILE THE|AUTHOR IS|AWAY ON|RESEARCH.")],   # 作者取材のため…休載いたします。
    14: [([(37, 3, 53, 101), (20, 37, 36, 125), (2, 95, 18, 190)], BLACK, "h",
          "BALL KID 2|IS TAKING|A BREAK.|THE AUTHOR|IS SICK.")],     # 作者急病のため…
    15: [([(1, 8, 13, 46)], BLUE, "v", "WHIRR"),                      # ウィーン
         ([(1, 58, 13, 94)], BLUE, "v", "WHIRR"),
         ([(45, 99, 54, 142)], BLACK, "v", "PLAY!"),                  # かいまく!!
         ([(1, 150, 13, 190)], BLUE, "v", "WHIRR")],
    16: [([(45, 3, 54, 46)], BLACK, "v", "PLAY!"),                    # かいまく!!
         ([(41, 51, 54, 82)], BLUE, "v", "POP"),                      # パカ
         ([(41, 99, 54, 140)], BLUE, "v", "CHOMP"),                   # カプッ
         ([(45, 147, 54, 190)], BLACK, "v", "PLAY!")],
    17: [([(45, 3, 54, 46)], BLACK, "v", "WIN!!"),                    # ゆうしょう!!
         ([(41, 51, 54, 82)], BLUE, "v", "POP"),                      # パカ
         ([(41, 99, 54, 126)], BLUE, "v", "POP!"),                    # パッ
         ([(45, 147, 54, 190)], BLACK, "v", "BLIND")],                # 見えない。
}
# where the text goes when not over what was erased: strip -> {item index: (x0, y0, x1, y1)}
AREAS = {2: {0: (1, 4, 24, 20)}, 4: {1: (41, 6, 54, 40), 4: (41, 102, 54, 136)}, 11: {0: (1, 3, 15, 10)},
         13: {0: (2, 40, 54, 132)}, 14: {0: (2, 44, 54, 160)}}
# paper holes of a rect filled first: the kusudama banner's 祝 (paper on blue) -> plain blue banner
FILLS = {17: [((19, 113, 32, 123), BLUE), ((19, 161, 32, 171), BLUE)]}


def lorom(a):
    return (a >> 16 & 0x7F) << 15 | a & 0x7FFF


def ptr(rom, table, k):
    return lorom(int.from_bytes(rom[table + 3 * k:table + 3 * k + 3], "little"))


def _tile_px(blk, t):
    return [[(blk[t * 16 + 2 * y] >> (7 - x) & 1) | (blk[t * 16 + 2 * y + 1] >> (7 - x) & 1) << 1 for x in range(8)]
            for y in range(8)]


def _tile_bytes(rows):
    out = bytearray(16)
    for y, row in enumerate(rows):
        for x, v in enumerate(row):
            out[2 * y] |= (v & 1) << (7 - x)
            out[2 * y + 1] |= (v >> 1) << (7 - x)
    return bytes(out)


def picture(orig, k):
    """(pixels[y][x], tile block, defs offset, index offset, metatile count)."""
    blk = decompress(orig, ptr(orig, TILES_T, k))[0]
    defs, idx = ptr(orig, DEFS_T, k), ptr(orig, IDX_T, k)
    index = [int.from_bytes(orig[idx + 2 * i:idx + 2 * i + 2], "little") for i in range(64)]
    px = [[0] * W for _ in range(H)]
    for R in range(H // 8):
        for C in range(W // 8):
            m = index[(R // 4) * 8 + C // 4]
            w = int.from_bytes(orig[defs + m * 32 + 2 * ((R % 4) * 4 + C % 4):][:2], "little")
            rows = _tile_px(blk, w & 0x3FF)
            for y in range(8):
                for x in range(8):
                    px[R * 8 + y][C * 8 + x] = rows[7 - y if w & 0x8000 else y][7 - x if w & 0x4000 else x]
    return px, blk, defs, idx, max(index) + 1


def _glyph(ch):
    return QMARK if ch == "?" else namefont.GLYPHS[ch]


def _ink(mode, text):
    """{(x, y)} from (0, 0), width, height."""
    ink = set()
    if mode == "h":
        lines = text.split("|")
        ws = []
        for n, line in enumerate(lines):
            x = 0
            for ch in line:
                g = _glyph(ch)
                ink |= {(x + dx, n * 8 + y) for y, row in enumerate(g[:6]) for dx, p in enumerate(row) if p == "#"}
                x += len(g[0]) + 1
            ws.append(x - 1)
        w = max(ws)
        out = set()   # centre each line
        for x, y in ink:
            out.add((x + (w - ws[y // 8]) // 2, y))
        return out, w, 8 * len(lines) - 2
    cols = text.split("|")
    h = 0
    for n, column in enumerate(cols):
        y = 0
        for ch in column:
            if ch == " ":
                y += 3
                continue
            g = _glyph(ch)
            rows = [i for i, r in enumerate(g) if "#" in r]
            ink |= {(n * 6 + (5 - len(g[i])) // 2 + dx, y + i - rows[0]) for i in rows for dx, p in enumerate(g[i])
                    if p == "#"}
            y += rows[-1] - rows[0] + 2
        h = max(h, y - 1)
    return ink, 6 * len(cols) - 1, h


def edit(px, k):
    for (x0, y0, x1, y1), colour in FILLS.get(k, ()):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                if px[y][x] == 0:
                    px[y][x] = colour
    for n, (rects, colour, mode, text) in enumerate(COMICS[k]):
        gone = [(x, y) for x0, y0, x1, y1 in rects for y in range(y0, y1 + 1) for x in range(x0, x1 + 1)
                if px[y][x] == colour]
        assert gone, (k, n, "nothing erased")
        for x, y in gone:
            px[y][x] = 0
        if not text:
            continue
        ink, w, h = _ink(mode, text)
        ax0, ay0, ax1, ay1 = AREAS.get(k, {}).get(n) or (min(r[0] for r in rects), min(r[1] for r in rects),
                                                          max(r[2] for r in rects), max(r[3] for r in rects))
        assert w <= ax1 - ax0 + 1 and h <= ay1 - ay0 + 1, (k, text, w, h, (ax0, ay0, ax1, ay1))
        gx = (min(x for x, _ in gone) + max(x for x, _ in gone) + 1 - w) // 2
        gy = (min(y for _, y in gone) + max(y for _, y in gone) + 1 - h) // 2
        if n in AREAS.get(k, {}):
            gx, gy = (ax0 + ax1 + 1 - w) // 2, (ay0 + ay1 + 1 - h) // 2
        gx, gy = min(max(gx, ax0), ax1 + 1 - w), min(max(gy, ay0), ay1 + 1 - h)
        for x, y in ink:
            px[gy + y][gx + x] = colour


def comics(orig):
    """({tile block: [append fn]}, {index offset: bytes}, [(defs bytes, [pointer offsets])])."""
    from gfx import DESCRIPTORS
    lz, raw, blobs = {}, {}, []
    for k in COMICS:
        px, blk, defs, idx, nmeta = picture(orig, k)
        old = [row[:] for row in px]
        edit(px, k)
        tiles = {bytes(blk[t * 16:t * 16 + 16]): t for t in range(len(blk) // 16 - 1, -1, -1)}
        new_tiles = []
        index = [int.from_bytes(orig[idx + 2 * i:idx + 2 * i + 2], "little") for i in range(64)]
        dbytes = bytearray(orig[defs:defs + nmeta * 32])
        private = {}
        for R in range(H // 8):
            for C in range(W // 8):
                cell = [px[R * 8 + y][C * 8:C * 8 + 8] for y in range(8)]
                if cell == [old[R * 8 + y][C * 8:C * 8 + 8] for y in range(8)]:
                    continue
                tb = _tile_bytes(cell)
                if tb not in tiles:
                    tiles[tb] = len(blk) // 16 + len(new_tiles)
                    new_tiles.append(tb)
                pos = (R // 4) * 8 + C // 4
                if pos not in private:
                    private[pos] = len(dbytes) // 32
                    dbytes += dbytes[index[pos] * 32:index[pos] * 32 + 32]
                    index[pos] = private[pos]
                o = private[pos] * 32 + 2 * ((R % 4) * 4 + C % 4)
                w = int.from_bytes(dbytes[o:o + 2], "little")
                dbytes[o:o + 2] = (w & 0x3C00 | tiles[tb]).to_bytes(2, "little")
        assert len(blk) // 16 + len(new_tiles) <= 0x100, (k, "tiles")
        src = ptr(orig, TILES_T, k)
        DESCRIPTORS[src] = [TILES_T + 3 * k - 3]
        lz[src] = [lambda b, add=b"".join(new_tiles): b.extend(add)]
        raw[idx] = b"".join(m.to_bytes(2, "little") for m in index)
        blobs.append((bytes(dbytes), [DEFS_T + 3 * k]))
    return lz, raw, blobs


def preview(rom, out):
    """All strips as built (rom = built image bytes): PNG at 3x."""
    from PIL import Image
    pal = [(235, 225, 210), (200, 40, 40), (40, 40, 40), (120, 120, 220)]
    im = Image.new("RGB", (len(COMICS) * 60, H), (0, 0, 0))
    for j, k in enumerate(COMICS):
        px = picture(rom, k)[0]
        for y in range(H):
            for x in range(W):
                im.putpixel((j * 60 + x, y), pal[px[y][x]])
    im.resize((im.width * 3, H * 3), Image.NEAREST).save(out)
