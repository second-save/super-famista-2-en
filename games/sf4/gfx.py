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
            meta.defs[meta._at(s, row + h, c) + 1] &= 0x3F   # new glyph tiles: no flips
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
    # stadium select (BG3 2bpp): tiles $B2:911D, defs $B4:8A40, index $B4:DDD0 (built at boot into $7E:D800)
    (0x19111D, 0x1A0A40, (0x1A5DD0,), 2, 7, 24, span(0x01, 0x24), 3, 1, (4, 27), "STADIUM SELECT", 2),
]


def headers(orig, out, metas):
    for tsrc, dsrc, idx, row, c0, c1, pool, glyph, shadow, clear, text, *bpp in HEADERS:
        bpp = bpp[0] if bpp else 4
        meta = metas.setdefault(dsrc, Meta(orig, idx, bytearray(decompress(orig, dsrc)[0])))
        rect = header(meta, row, c0, c1, pool, clear)

        def tiles(b, rect=rect, pool=pool, glyph=glyph, shadow=shadow, text=text, bpp=bpp):
            gfxtext.BPP = bpp
            for t in pool:
                erase(b, 0, [[t]], glyph=(glyph, shadow), bg=0)
            draw(b, 0, rect, text, fill=glyph, outline=shadow, shadow=True)
        out.setdefault(tsrc, []).append(tiles)


def cell_tiles(block, top, bot, ch, fill, bg, bpp=4):
    """An 8x16 character cell (Spleen, not bold) in two tiles: fill on bg, ink centred. bg may be (bg, shadow) for
    a drop shadow right/below the ink, or (bg, edge, "outline") for a 1 px outline."""
    gfxtext.BPP = bpp
    bg, shadow, *ring = bg if isinstance(bg, tuple) else (bg, None)
    near = [(-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1)] if ring else [(1, 0), (0, 1), (1, 1)]
    m = gfxtext.bdf()[ch] if ch != " " else ["."] * 16   # 16 rows, baseline kept
    x0 = max(0, ((7 if shadow is not None else 8) - len(m[0])) // 2)

    def ink(x, y):
        row = m[y] if 0 <= y < len(m) else ""
        return 0 <= x - x0 < len(row) and row[x - x0] == "#"
    for half, t in ((0, top), (8, bot)):
        for y in range(8):
            for x in range(8):
                Y = half + y
                v = fill if ink(x, Y) else shadow if shadow is not None and any(
                    ink(x - i, Y - j) for i, j in near) else bg
                gfxtext._put(block, t * 8 * bpp, x, y, v)


# Picture labels: bars of 2 tile rows with a plain background, set in character cells: every letter used gets two
# tiles from the pool (the Japanese labels' tiles), shared by the group's labels.
# (tiles LZ, defs LZ, index lists, pool, fill, bg, [((row, first col, cells), English)])
# Tryout BG1 glyph tiles freed by the labels below (262).
TRY_POOL = (span(0x04, 0x13) + span(0x15, 0x38) + span(0x41, 0x73) + span(0x78, 0x7D) + span(0x7F, 0x84)
            + [0x86, 0x87, 0x8A, 0x8B] + span(0x8E, 0xA1) + span(0xAB, 0x125))
LABELS = [
    (0x088000, 0x182DA4, (0x1A6A50,), span(0xEE, 0x111) + span(0x1C9, 0x1ED), 5, 6, [   # main menu
        ((12, 2, 8), "ONE GAME"), ((12, 12, 8), "3 GAMES"), ((12, 22, 8), "TRYOUT"),   # 1戦勝負 3戦勝負 入団テスト
        ((24, 2, 8), "LEAGUE"), ((24, 12, 8), "ALL-STAR"), ((24, 22, 8), "OPTIONS")]),  # リーグ戦 オールスター オプション
    (0x094E8D, 0x18D10F, (0x1A3792,), span(0x168, 0x17E), 5, 6, [                        # mode select
        ((24, 10, 12), "ROOKIE LIST")]),                                                   # 新入団選手一覧
    # options: tiles $A6:A27D, defs $B4:81DF, index $B4:E7D0; glyph 7, shadow 13 on 0
    (0x13227D, 0x1A01DF, (0x1A67D0,), span(0x04, 0x0D) + [0x12] + span(0x14, 0x1B) + span(0x22, 0x75), 7, (0, 13), [   # EXIT uses $13
        ((3, 6, 10), "INNINGS"), ((6, 6, 10), "ERRORS"),       # イニング数 エラー設定
        ((9, 6, 10), "GAME TYPE"),                              # 試合展開
        ((12, 6, 10), "P1 AUTO"), ((15, 6, 10), "P2 AUTO"),     # P1オート P2オート
        ((18, 6, 10), "SOUND"), ((21, 8, 8), "HECKLING")]),
    # league title menu: tiles $96:DBBB, defs $B1:F9FA, index $B4:DB50; glyph 4, outline 5 on 0
    (0x0B5BBB, 0x18F9FA, (0x1A5B50,), span(0x4D, 0x55) + span(0x59, 0x61) + span(0x6C, 0x6F) + span(0x78, 0x7B)
     + span(0x8D, 0x94) + span(0xA1, 0xA8) + span(0xB7, 0xB9) + span(0xC4, 0xC6), 4, (0, 5, "outline"), [
        ((7, 22, 9), "NEW SOLO"), ((10, 22, 9), "NEW GROUP"), ((13, 22, 9), "CONTINUE"),   # ひとりで/みんなで
        ((15, 25, 3), "GMS")]),                                                              # はじめから つづきから 試合
    # league records: tiles $A7:8AC1, defs $AD:FBA3, 4 screens $B3:FA00 (settings) /FA80 (standings) /FB00 (vs)
    # /FB80 (team stats); glyph 2, shadow 3 on 0.
    (0x138AC1, 0x16FBA3, (0x19FA00, 0x19FA80, 0x19FB00, 0x19FB80),
     [0x4E, 0x4F, 0x54, 0x55] + span(0x77, 0x86) + span(0xA2, 0xB9) + span(0x3B, 0x3E) + span(0x40, 0x4C)
     + span(0x4E, 0x52) + span(0x54, 0x6E), 2, (0, 3), [
        ((0, 10, 5, 5), "TEAMS"), ((0, 14, 5, 4), "EACH"), ((0, 16, 6, 5), " GMS)"),   # チーム 回戦 試合)
        ((0, 20, 5, 5), "INNS"), ((0, 24, 2, 6), "DH"),                                # イニング DH制 (settings)
        ((1, 6, 11, 2), "G"), ((1, 6, 15, 2), "W"), ((1, 6, 19, 2), "L"), ((1, 6, 22, 4), "PCT"),
        ((1, 6, 28, 2), "GB"),                            # 試 勝 敗 勝率 差 (standings)
        ((3, 6, 7, 2), "R"), ((3, 6, 11, 2), "RA"), ((3, 6, 14, 4), "AVG"), ((3, 6, 19, 4), "ERA"),
        ((3, 6, 25, 2), "HR"), ((3, 6, 29, 2), "SB")]),   # 得 失 打率 防率 本 盗 (team stats)
    # league player stats (team batting, top 30): tiles $B2:8A62, defs $B4:871C, index $B4:BC92 / $B4:BD12
    (0x190A62, 0x1A071C, (0x1A3C92, 0x1A3D12), span(0x06, 0x07) + span(0x09, 0x1A), 2, (0, 3), [
        ((4, 12, 2), "AB"), ((4, 15, 4), "AVG"), ((4, 20, 2), "HR"), ((4, 23, 3), "RBI"),  # 打 打率 本 点
        ((4, 28, 2), "SB")]),                                                                # 盗   # サウンド 野次
    # Tryout: tiles $9D:8000, defs $AE:DBB8, screens $B3:EE00 (name) /EE80 (profile) /EF00 (events) /EF80 (result);
    # ink 1, shadow 2 on 0. Kept: frames, ( P m POINTS, YES NO.
    # ink 2 (white), shadow 1, as JP (bubbles and table labels alike).
    (0x0E8000, 0x175BB8, (0x19EE00, 0x19EE80, 0x19EF00, 0x19EF80), TRY_POOL, 2, (0, 1), [
        ((0, 2, 4, 17), "What's your name?"),                                    # 名前を教えてくれ
        ((1, 2, 8, 14), "Tell me about".ljust(14)), ((1, 4, 8, 14), "yourself.".ljust(14)),   # 個人データを教えてくれ
        ((3, 2, 4, 18), "Well done! You".ljust(18)), ((3, 4, 4, 18), "passed the test!".ljust(18)),   # おめでとう!
        ((3, 6, 4, 18), "Come join us!".ljust(18)),                    # みごとテストに合格だ! ぜひウチに来てくれ
        ((3, 21, 6, 20), "Sign with us? (save)"),                                  # 入団(save)しますか?
        ((1, 8, 4, 6), "NAME"), ((1, 12, 4, 6), "BORN"), ((1, 16, 4, 6), "POS."),   # 名前 誕生日 守備
        ((1, 19, 4, 6), "T/B"), ((1, 22, 4, 6), "COLOR"), ((1, 25, 4, 6), "NUMBER"),   # 投打 好きな色 好きな数
        ((1, 11, 15, 2), ""), ((1, 13, 13, 2), "/"), ((1, 13, 17, 2), ""),        # 年 月 日: "1980" / " 1/ 1"
        ((1, 11, 24, 2), ""), ((1, 13, 22, 2), "/"), ((1, 13, 26, 2), ""),
        ((1, 19, 13, 2), " /"), ((1, 19, 17, 2), ""), ((1, 19, 22, 2), " /"), ((1, 19, 26, 2), ""),   # 右投右打
        ((2, 12, 1, 4), "RUN"), ((2, 14, 1, 4), "ARM"), ((2, 16, 1, 4), "BAT"),   # 走塁 遠投 打撃
        ((2, 18, 1, 4), "HR".ljust(4)), ((2, 20, 1, 4), "FLD"), ((2, 22, 1, 4), "PTCH"),  # HR 守備 投球
        ((2, 25, 1, 4), "SUM"),                                                    # 計
        ((2, 12, 8, 2), "s"), ((2, 12, 21, 2), "s"),                               # 秒
        ((2, 16, 10, 2), ""), ((2, 16, 23, 2), ""), ((2, 20, 10, 2), ""), ((2, 20, 23, 2), ""),   # 個 球 個
        ((2, 22, 10, 2), ""), ((2, 22, 23, 2), ""),
        ((3, 11, 3, 4), "NAME")]),                                                 # 名前
]


def labels(orig, out, metas):
    for tsrc, dsrc, idx, pool, fill, bg, items in LABELS:
        meta = metas.setdefault(dsrc, Meta(orig, idx, bytearray(decompress(orig, dsrc)[0])))
        letters = sorted({c for _, t in items for c in t} - {" "})
        assert 2 * len(letters) + 1 <= len(pool), f"{tsrc:#x}: pool too small"
        tiles = {c: (pool[2 * i], pool[2 * i + 1]) for i, c in enumerate(letters)}
        blank = pool[2 * len(letters)]
        for where, text in items:
            s, row, c0, n = where if len(where) == 4 else (0, *where)   # (screen,) row, first col, cells
            assert len(text) <= n, text
            for k, ch in enumerate(text.center(n)):
                top, bot = tiles[ch] if ch != " " else (blank, blank)
                for r, t in ((row, top), (row + 1, bot)):
                    meta.set(s, r, c0 + k, t)
                    meta.defs[meta._at(s, r, c0 + k) + 1] &= 0x3F   # no flips (OPTIONS' last cell had both)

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


# Scoreboard card stadium name (BG3 LZ $AE:B5BE, same layout as the team plates, stadium order; ink 1, edge 3)
STAD_CARD = 0x1735BE
STAD_CARD_NAMES = ["EGG/DOME", "JINGU/PARK", "MARINE", "TOKORO/ZAWA", "HARBOR/SIDE", "SHACHI/HOKO", "MT./ROKKO",
                   "URA-/ROKKO", "DEER/COOKIE", "SHAMOJI", "YUMMY/DOME", "NAMCO"]   # STADIUMS, 2 lines when long


def team_plates(out, src=TEAM_PLATES, names=TEAM_NAMES, colours=None):
    caption_px = load("gfx").caption_px

    def fn(b):
        for k, text in enumerate(names):
            fill, outline = colours or plate_colours(b, k)
            px = caption_px(text)
            for h in (0, 1):
                for c in range(6):
                    o = (12 * k + h * 6 + c) * 16
                    for y in range(8):
                        row = [{0: 0, 1: outline, 3: fill}[v] for v in px[h * 8 + y][c * 8:c * 8 + 8]]
                        b[o + 2 * y] = sum((v & 1) << (7 - x) for x, v in enumerate(row))
                        b[o + 2 * y + 1] = sum((v >> 1) << (7 - x) for x, v in enumerate(row))
    out.setdefault(src, []).append(fn)


# Stadium select name plates: OBJ 4bpp LZ $99:F12E (resumable LZ), 16x16 sprite s = sheet tiles (s//8)*32 + (s%8)*2
# (+1, +16, +17); plate k = sprites 3k..3k+2 (48x16). Inside the frame (x 2-45, y 2-13): bg 6, ink 1, shadow 5.
STAD_PLATES = 0x0CF12E
STADIUMS = ["EGG DOME",      # たまごドーム (Tokyo Dome)
            "JINGU PARK",    # じんぐうのもり (Jingu Stadium)
            "MARINE",        # マリン
            "TOKOROZAWA",    # ところざわ (Seibu)
            "HARBORSIDE",    # みなとのよこ (Yokohama, as SF3)
            "SHACHIHOKO",    # しゃちほこ (Nagoya's golden roof fish)
            "MT. ROKKO",     # ろっこうさん (as SF2)
            "URA-ROKKO",     # うらろっこう: "back of Rokko"
            "DEER COOKIE",   # しかせんべい (Nara)
            "SHAMOJI",       # しゃもじ: rice paddle (Hiroshima)
            "YUMMY DOME",    # うまかドーム (as SF3)
            "NAMCO"]         # ナムコ


def stadium_plates(out):
    import namefont

    def fn(b):
        gfxtext.BPP = 4

        def tile(s, h, c):
            return (s // 8) * 32 + (s % 8) * 2 + h * 16 + c
        for k, text in enumerate(STADIUMS):
            def at(x, y):
                return tile(3 * k + x // 16, y // 8, x % 16 // 8) * 32, x % 8, y % 8
            for y in range(2, 14):
                for x in range(2, 46):   # the frame's right edge is x 46-47
                    if gfxtext._get(b, *at(x, y)) in (1, 3, 5):
                        gfxtext._put(b, *at(x, y), 6)
            w = namefont.width(text)
            assert w + 1 <= 42, (text, w)
            x, gp = 3 + (42 - w - 1) // 2, namefont.gaps(text) + [0]
            for c, g in zip(text, gp):
                for yy, row in enumerate(namefont.GLYPHS[c][:6]):
                    for dx, p in enumerate(row):
                        if p == "#":
                            gfxtext._put(b, *at(x + dx, 5 + yy), 1)
                            for sx, sy in ((1, 0), (1, 1), (0, 1)):
                                if gfxtext._get(b, *at(x + dx + sx, 5 + yy + sy)) == 6:
                                    gfxtext._put(b, *at(x + dx + sx, 5 + yy + sy), 5)
                x += len(namefont.GLYPHS[c][0]) + g
    out.setdefault(STAD_PLATES, []).append(fn)


# Stadium select description box (BG3 rows 18-25, cols 8-23, 8x16 cells): template from the header's metatile map
# (defs $B4:8A40), overlaid by $83:E1AB with record k ($83:FB62 + $5A*k, bytes = BG3 tile $100 + byte, font LZ
# $A5:9800): +0/+2 capacity thousands (top/bottom, cols 13-14), +4/+F row 20 cols 11-21, +1A/+2A and +3A/+4A the
# two comment lines (16 cells). Font redrawn: char i -> top tile (i//16)*32 + i%16, bottom +16; ink 1 on 3.
STAD_FONT, STAD_DESC, STAD_DEFS = 0x129800, 0x1FB62, 0x1A0A40
STAD_CHARS = " 0123456789m,./:!'-?ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
# (capacity thousands, centre m, sides m, comment line 1, line 2)
STAD_DESCS = [(56, 122, 100, "Looks big, but", "it's cramped!!"),        # 広そうだが、外野はせまい!!
              (47, 120, 91, "Small park, but", "a deep outfield."),     # 小さい球場だが、外野は深い。
              (30, 122, 99, "Kanto's biggest", "ballpark."),            # 関東では、最大の広さの球場だ。
              (37, 120, 95, "Standard size,", "with low fences."),      # 標準的な広さで、フェンスが低い。
              (30, 118, 94, "Standard size,", "but high fences!"),      # 広さは標準的だがフェンスは高い!
              (35, 119, 91, "Short lines mean", "lots of homers."),     # 両翼が短くホームランもよくでる。
              (55, 120, 96, "Deep outfield, a", "fielder's bane!"),     # 外野が深く、守備泣かせの球場だ!
              (35, 122, 99, "Kansai's biggest", "ballpark."),           # 関西では、最大の広さの球場だ。
              (32, 120, 92, "Kansai's tiniest", "park. Cramped!"),      # 関西最小の球場で外野もせまい。
              (32, 115, 91, "A small park for", "lots of homers."),     # ホームランのよくでる小さな球場。
              (48, 122, 100, "Biggest size AND", "tallest fences!!"),   # 広さもフェンスの高さも最大だ!!
              (7, 120, 92, "A small ballpark", "floating in air.")]     # 空中にうかんでいる小さな球場。
# template cells (row, first col, text): capacity label + ",000", the "CF ... LR ... m" frame of row 20
STAD_TEMPLATE = [(18, 8, "CAP."), (18, 12, " "), (18, 15, ",000    "), (20, 8, "CF "), (20, 22, "m ")]


def _stad_code(ch):
    i = STAD_CHARS.index(ch)
    return (i // 16) * 32 + i % 16


def stadium_desc(out, metas):
    meta = metas[STAD_DEFS]   # made by headers() (stadium header)
    for row, c0, text in STAD_TEMPLATE:
        for k, ch in enumerate(text):
            for h in (0, 1):   # cells may sit in a shared metatile: write the def directly (same text everywhere)
                o = meta._at(0, row + h, c0 + k)
                w = meta.defs[o] | meta.defs[o + 1] << 8
                meta.defs[o:o + 2] = ((w & 0xFC00) | 0x100 + _stad_code(ch) + 16 * h).to_bytes(2, "little")

    def fn(b):
        for ch in STAD_CHARS:
            t = 0x00 + _stad_code(ch)   # block tile n = BG3 tile $100 + n
            cell_tiles(b, t, t + 16, ch, 1, 3, bpp=2)
    out.setdefault(STAD_FONT, []).append(fn)


def stadium_records():
    """Raw ROM edits: the 12 description records."""
    raw = {}
    for k, (cap, cf, side, l1, l2) in enumerate(STAD_DESCS):
        cells = [f"{cap:>2}", f"{cf:>3}m LR {side:>3}", l1.ljust(16), l2.ljust(16)]
        assert all(len(s) == n for s, n in zip(cells, (2, 11, 16, 16))), cells
        r = bytearray()
        for s in cells:
            r += bytes(_stad_code(c) for c in s) + bytes(_stad_code(c) + 16 for c in s)
        raw[STAD_DESC + 0x5A * k] = bytes(r)
    return raw


# Common BG3 font (LZ $AD:B517, 8 loaders; ink 1 on 0): 8x16 kanji/kana cells at tile pairs t (top) / t+1, e.g.
# pitcher list hand type 右上 and the pitcher bar 右上投げ 防2.52 スタミナ18. Redrawn per pair as one letter.
GAME_FONT = 0x16B517
GAME_CELLS = {0xC0: "R", 0xC2: "L", 0xC4: "S",    # 右 左 両 (hand; S = switch)
              0x9C: "I", 0x9E: "O",               # 内 外 (+ 野: IF / OF / IOF, batter bar)
              0xA4: "B", 0xA6: " ", 0xA8: "A",    # 打 ち 率: "R打ち" -> "RB", 打率 -> "BA"
              0xD8: "O", 0xC6: "S", 0xC8: "U",    # 上 横 下 (over / side / under arm)
              0xCA: " ", 0xCC: " ",               # 投げ ("thrower": R O reads alone)
              0xCE: "E",                          # 防 (ERA)
              0xE8: "M", 0xEA: "G"}               # 監督 (manager)
GAME_TINY = {0xAA: "HR"}   # 本 (batting order "6本" = home runs)
GAME_STAMINA = "STAM"   # スタミナ: a 4x2 block, top tiles $D0-$D3, bottom $D4-$D7


def game_font(out):
    def fn(b):
        cell_tiles(b, 0xA0, 0xA2, "F", 1, 0, bpp=2)   # 野: a 16x16 glyph (A0 A1 / A2 A3)
        cell_tiles(b, 0xA1, 0xA3, " ", 1, 0, bpp=2)
        for t, ch in GAME_CELLS.items():
            cell_tiles(b, t, t + 1, ch, 1, 0, bpp=2)
        for i, ch in enumerate(GAME_STAMINA):
            cell_tiles(b, 0xD0 + i, 0xD4 + i, ch, 1, 0, bpp=2)
        import namefont
        for t, text in GAME_TINY.items():   # namefont capitals, bottom-aligned with the 8x16 digits
            ink, x = set(), 0
            for c in text:
                g = namefont.GLYPHS[c]
                ink |= {(x + dx, 8 + y) for y, row in enumerate(g[:6]) for dx, p in enumerate(row) if p == "#"}
                x += len(g[0]) + 1
            for y in range(16):
                for x in range(8):
                    gfxtext._put(b, (t + y // 8) * 16, x, y % 8, 1 if (x, y) in ink else 0)
    out.setdefault(GAME_FONT, []).append(fn)


# In-game HUD font (BG3 LZ $A8:EA9D; ink 1, shadow 3 right/below, on 0). 8x8 kanji: 本 $1A (1本 = home runs),
# 打点 $1B-$1C (RBI), 防 $1D (ERA). 8x16 cells (top t, bottom t+1): 回 $24, 表 $26, 裏 $28, 番 $2C ("1番." order).
HUD_FONT = 0x146A9D
HUD_TINY = [((0x1A,), "HR", 1), ((0x1B, 0x1C), "RBI", 1), ((0x1D,), "ER", 0)]   # (tiles, text, letter gap)
TRI_UP = ["...#....", "..###...", ".#####..", "#######."]
HUD_CELLS = {0x24: None,                       # 回: blank, the inning reads "1 ▲"
             0x26: TRI_UP,                     # 表 (top of the inning)
             0x28: TRI_UP[::-1],               # 裏 (bottom)
             0x2C: None}                       # 番: blank ("1 ." batting order)


def _hud_paint(b, tiles, ink):
    """ink: set of (x, y) over the tiles laid left to right (8x8 each); adds the shadow, clears the rest."""
    w = 8 * len(tiles)
    for x in range(w):
        for y in range(8):
            v = 1 if (x, y) in ink else 3 if ((x - 1, y) in ink or (x, y - 1) in ink or (x - 1, y - 1) in ink) else 0
            gfxtext._put(b, tiles[x // 8] * 16, x % 8, y, v)


def hud_font(out):
    import namefont

    def fn(b):
        gfxtext.BPP = 2
        for tiles, text, gap in HUD_TINY:
            w = sum(len(namefont.GLYPHS[c][0]) for c in text) + gap * (len(text) - 1)
            x, ink = (8 * len(tiles) - w) // 2, set()
            for c in text:
                g = namefont.GLYPHS[c]
                ink |= {(x + dx, 1 + y) for y, row in enumerate(g[:6]) for dx, p in enumerate(row) if p == "#"}
                x += len(g[0]) + gap
            _hud_paint(b, tiles, ink)
        for t, pat in HUD_CELLS.items():
            ink = {(x, 6 + y) for y, row in enumerate(pat or []) for x, p in enumerate(row) if p == "#"}
            _hud_paint(b, [t], {(x, y) for x, y in ink if y < 8})
            _hud_paint(b, [t + 1], {(x, y - 8) for x, y in ink if y >= 8})
    out.setdefault(HUD_FONT, []).append(fn)


# Options values: OBJ 4bpp LZ $9B:E350 (resumable LZ), 16x16 cell s = tiles (s//8)*32 + (s%8)*2 (+1, +16, +17);
# a value is a run of cells (the code places them). Spleen 8x16, fill 8, shadow 13 on 0.
OPT_VALUES = 0x0DE350
OPT_TEXT = [((10, 11), "ON"), ((12, 13), "OFF"),                         # あり なし
            ((16, 17, 18, 19), "NEVER"), ((20, 21, 22, 23), "AT TIMES"),   # てっぺき たまには (errors)
            ((36, 37, 38, 39), "OFTEN"),                                 # スタボロ
            ((24, 25, 26, 27), "SLUGFEST"), ((28, 29, 30, 31), "PITCHING"),  # 打撃戦 投手戦 (game type)
            ((32, 33, 34, 35), "CLOSE"),                                 # 白熱戦
            ((40, 41, 42, 43), "FLD+RUN"), ((48, 49, 50, 51), "FIELDING"),   # 守備&走塁 守備のみ (auto)
            ((56, 57, 58, 59), "STEREO"), ((60, 61, 62, 63), "MONO")]    # ステレオ モノラル


def opt_values(out):
    def fn(b):
        gfxtext.BPP = 4
        for cells, text in OPT_TEXT:
            w = 16 * len(cells)
            assert 8 * len(text) <= w, text
            x0 = (w - 8 * len(text)) // 2
            ink = set()
            for k, ch in enumerate(text):
                m = gfxtext.bdf()[ch] if ch != " " else []
                ink |= {(x0 + 8 * k + x, y) for y, row in enumerate(m) for x, p in enumerate(row) if p == "#"}
            for X in range(w):
                for y in range(16):
                    v = 8 if (X, y) in ink else 13 if {(X - 1, y), (X, y - 1), (X - 1, y - 1)} & ink else 0
                    s = cells[X // 16]
                    t = (s // 8) * 32 + (s % 8) * 2 + (y // 8) * 16 + (X % 16) // 8
                    gfxtext._put(b, t * 32, X % 8, y % 8, v)
    out.setdefault(OPT_VALUES, []).append(fn)


# Game banners (BG3 2bpp LZ $A9:A1C0, drawn by three 12-byte strings): banner k = tiles 36k + 12r + c (12x3 tiles,
# 96x24). Fill 1, outline 3 on 0.
BANNERS = 0x14A1C0
BANNER_TEXT = ["PLAY BALL", "LUCKY 7", "EXTRA INNS", "GAME OVER", "LAST INNING"]   # プレイボール ラッキー7 延長戦
#                                                                                  # ゲームセット 最終回


def banners(out):
    def fn(b):
        gfxtext.BPP = 2
        for k, text in enumerate(BANNER_TEXT):
            rows = [[36 * k + 12 * r + c for c in range(12)] for r in range(3)]
            b[36 * k * 16:(36 * k + 36) * 16] = bytes(36 * 16)
            bold = len(text) <= 9
            draw(b, 0, rows, text, fill=1, outline=3, bold=bold)
    out.setdefault(BANNERS, []).append(fn)


# All-star East/West panels: 東 / 西 drawn in BG1 tiles (LZ $91:DD72, 4bpp, tile n at n*32), on a banded background
# (dithered bands, period 2: the band's colour at (x, y) = its bg tile's pixel at (x % 2, y)). East: kanji b fill,
# c/d edges on bands 2/3/4; West: kanji 5 fill, 6/7 edges on bands b/c/d. Erase: tiles per tile row 13-18 (row 18
# also holds player heads: only y < 7); draw: unique tiles only.
ASTAR = 0x08DD72
ASTAR_PANELS = [  # (text, kanji colours, {row: tiles to erase}, draw rows 13-17 x cols, {row: bg tile}, row-18 bg)
    ("EAST", (0xB, 0xC, 0xD), {13: span(0xA3, 0xAA), 14: span(0xB5, 0xBB), 15: span(0xC5, 0xCA),
                               16: span(0xD5, 0xDA), 17: span(0xE6, 0xEC), 18: span(0xF9, 0xFF)},
     [span(0xA4, 0xA9), span(0xB5, 0xBA), span(0xC5, 0xCA), span(0xD5, 0xDA), span(0xE6, 0xEB)],
     {13: 0x71, 14: 0xB4, 15: 0x90, 16: 0xD4, 17: 0xE4}, 4),
    ("WEST", (5, 6, 7), {13: span(0xAB, 0xB3), 14: span(0xBC, 0xC4), 15: span(0xCB, 0xD3), 16: span(0xDB, 0xE3),
                         17: span(0xED, 0xF6), 18: span(0x100, 0x109)},
     [span(0xAC, 0xB3), span(0xBD, 0xC4), span(0xCC, 0xD3), span(0xDC, 0xE3), span(0xEE, 0xF5)],
     {13: 0xAB, 14: 0xBC, 15: 0xCB, 16: 0xDB, 17: 0xED}, 0xD),
]


def all_star(out):
    import namefont

    def fn(b):
        gfxtext.BPP = 4
        for text, kanji, erase_rows, draw_rows, bgs, bg18 in ASTAR_PANELS:
            band = {row: [[gfxtext._get(b, t * 32, x, y) for x in (0, 1)] for y in range(8)] for row, t in bgs.items()}
            for row, tiles in erase_rows.items():
                for t in tiles:
                    for y in range(7 if row == 18 else 8):
                        for x in range(8):
                            if gfxtext._get(b, t * 32, x, y) in kanji:
                                gfxtext._put(b, t * 32, x, y, band[row][y][x % 2] if row in band else bg18)
            w, h = 8 * len(draw_rows[0]), 8 * len(draw_rows)
            sx, sy = 2, 4   # namefont capitals scaled 2x wide, 4x tall: 24 px of 40
            gw = sum(len(namefont.GLYPHS[c][0]) for c in text) * sx + 2 * (len(text) - 1)
            x0, y0, ink = (w - gw) // 2, (h - 6 * sy) // 2, set()
            for c in text:
                g = namefont.GLYPHS[c]
                ink |= {(x0 + dx * sx + i, y0 + y * sy + j) for y, row in enumerate(g[:6])
                        for dx, p in enumerate(row) if p == "#" for i in range(sx) for j in range(sy)}
                x0 += len(g[0]) * sx + 2
            ring = {(x + i, y + j) for x, y in ink for i in (-1, 0, 1) for j in (-1, 0, 1)} - ink
            for (x, y), v in [(p, kanji[2]) for p in ring] + [(p, kanji[0]) for p in ink]:
                if 0 <= x < w and 0 <= y < h:
                    gfxtext._put(b, draw_rows[y // 8][x // 8] * 32, x % 8, y % 8, v)
    out.setdefault(ASTAR, []).append(fn)


# League settings column heads (BG1 sheet 0x138AC1, screen $B3:FA00): small kana (fill 2, shadow 3) over tile rows
# 5-7, cols 15-30, between dividers (colours b/1). Erased (2/3 -> 0) and set in namefont capitals on row 6.
LSET_ROWS = [span(0x09, 0x0B) + span(0x0D, 0x0F) + span(0x10, 0x15), span(0x17, 0x26), span(0x28, 0x37)]
LSET_STRIP = span(0x17, 0x26)   # row 6, cols 15-30
LSET_HEADS = ["PLAYER", "MGR", "HOME PARK"]   # プレイヤー イニシャル ホームグラウンド


def league_set(out):
    import namefont

    def fn(b):
        gfxtext.BPP = 4
        for tiles in LSET_ROWS:
            for t in tiles:
                for y in range(8):
                    for x in range(8):
                        if gfxtext._get(b, t * 32, x, y) in (2, 3):
                            gfxtext._put(b, t * 32, x, y, 0)
        cols = [x for x in range(128) if gfxtext._get(b, LSET_STRIP[x // 8] * 32, x % 8, 4) == 0xB]
        segs = list(zip(cols, cols[1:]))
        assert len(segs) == len(LSET_HEADS), cols
        ink = set()
        for (a, z), text in zip(segs, LSET_HEADS):
            w = namefont.width(text)
            x = a + 2 + (z - a - 2 - w) // 2
            assert x > a + 1 and x + w < z, (text, a, z, w)
            for c, g in zip(text, namefont.gaps(text) + [0]):
                ink |= {(x + dx, 1 + yy) for yy, row in enumerate(namefont.GLYPHS[c][:6])
                        for dx, p in enumerate(row) if p == "#"}
                x += len(namefont.GLYPHS[c][0]) + g
        for (px, py), v in [((x + 1, y + 1), 3) for x, y in ink] + [(p, 2) for p in ink]:
            gfxtext._put(b, LSET_STRIP[px // 8] * 32, px % 8, py, v)
    out.setdefault(0x138AC1, []).append(fn)


# Tryout profile / result card kanji (BG3 2bpp LZ $A7:C7DD, tile $200 + slot: 16x16 = tiles s, s+1 / s+2, s+3;
# ink 1, shadow 3). Slots get 2 Spleen letters, or tiny namefont capitals when longer (spanning the slots given).
TRY_KANJI = 0x13C7DD
TRY_SLOTS = {
    0x30: " R", 0x2C: " L", 0x60: " S",                          # 右 左 両 (hand; pitcher card: break direction)
    0xA0: "RO", 0xA4: "LO", 0xA8: "RS", 0xAC: "LS",              # 右上 左上 右横 左横 (arm: overhand / sidearm)
    0x90: " M", 0x94: "GR", 0x64: "P ", 0x88: "C ",              # 監督, positions (see TRY_POSITIONS)
    0x70: "1B", 0x74: "2B", 0x78: "3B", 0x80: "SS", 0x6C: "OF",
    0x00: "AV", 0x04: "G ", 0x08: "HR", 0xCC: "RB", 0x0C: "I ",  # 打率 本 打点 (card)
    0x10: "SP", 0x14: "D ", 0x20: " /", 0xD4: "FO", 0xC8: "RM",  # 走力, 投 ("R / R"), 投法
    0xB8: "RE", 0xBC: "SU", 0xC0: "LT", 0xC4: "S ",              # 結果発表
}
TRY_TINY = [((0x40,), "YEL"), ((0x44,), "RED"), ((0x48,), "BLU"), ((0x4C,), "BLK"),   # 黄 赤 青 黒
            ((0x50,), "GLD"), ((0x54,), "SLV"), ((0x58,), "GRN"), ((0x5C,), "PUR"),   # 金 銀 緑 紫
            ((0x18,), "DEF"), ((0x1C,), "ARM"), ((0x38,), "ERA"), ((0xB0, 0xB4), "STAMINA")]   # 守 肩 防 スタミナ
# Position table $85:ADF8 (3 slots each; the profile draws the first two for entries 0-2): MGR P C 1B 2B 3B SS OF.
TRY_POSITIONS = (0x2ADF8, bytes.fromhex("90948c00 20248c0088248c00 707c2400 747c2400 787c2400 80842400 6c682400"),
                 bytes([0x90, 0x94, 0x8C, 0, 0x8C, 0x64, 0x8C, 0, 0x8C, 0x88, 0x8C, 0] + sum(
                     ([0x8C, s, 0x8C, 0] for s in (0x70, 0x74, 0x78, 0x80, 0x6C)), [])))
# Result card slot immediates (LDA #slot): (offset of the operand byte, original, new)
TRY_IMM = [(0x2B63B, 0x00, 0x8C),   # 打 after the bats hand: blank
           (0x2B6F5, 0x00, 0xCC),   # 打 of 打点: "RB"
           (0x2B7FD, 0x20, 0xD4)]   # 投 of 投法: "FO"


def _tiny_slots(b, slots, text):
    import namefont
    ink, x = set(), 0
    for c in text:
        g = namefont.GLYPHS[c]
        ink |= {(x + dx, 5 + y) for y, row in enumerate(g[:6]) for dx, p in enumerate(row) if p == "#"}
        x += len(g[0]) + 1
    w = 16 * len(slots)
    x0 = (w - x) // 2
    ink = {(px + x0, py) for px, py in ink}
    for X in range(w):
        for Y in range(16):
            v = 1 if (X, Y) in ink else 3 if {(X - 1, Y), (X, Y - 1), (X - 1, Y - 1)} & ink else 0
            t = slots[X // 16] + (X % 16) // 8 + 2 * (Y // 8)
            gfxtext._put(b, t * 16, X % 8, Y % 8, v)


def try_kanji(out):
    def fn(b):
        for s, text in TRY_SLOTS.items():
            for i, ch in enumerate(text):
                cell_tiles(b, s + i, s + 2 + i, ch, 1, (0, 3), bpp=2)
        gfxtext.BPP = 2
        for slots, text in TRY_TINY:
            _tiny_slots(b, slots, text)
    out.setdefault(TRY_KANJI, []).append(fn)


def tryout_code(orig):
    off, old, new = TRY_POSITIONS
    assert orig[off:off + len(old)] == old
    out = {off: new}
    for at, was, now in TRY_IMM:
        assert orig[at - 1] == 0xA9 and orig[at] == was, hex(at)
        out[at] = bytes([now])
    return out


# Tryout event HUD (BG3 2bpp LZ $AD:BC69, byte-string panel templates in bank $85): words in ink 2, outline 1 on a
# 0/3 checkerboard. (top tiles, bottom tiles, English)
TRY_HUD = 0x16BC69
TRY_HUD_WORDS = [(span(0x64, 0x67), span(0x68, 0x6B), "TIME"),    # タイム (base running)
                 (span(0x14, 0x17), span(0x18, 0x1B), "ANG."),   # 角度 (long throw)
                 (span(0x5C, 0x5F), span(0x60, 0x63), "HITS"),    # ヒット (batting)
                 ([0x48, 0x49], [0x4A, 0x4B], ")"),               # 投 of "1投 2投" (throw results): "1)" "2)"
                 ([0x4C, 0x4D], [0x4E, 0x4F], ")"),               # 打 of "1打 2打 3打" (HR distance)
                 ([0x54, 0x55, 0x58, 0x59], [0x56, 0x57, 0x5A, 0x5B], "BALL")]   # 球目 ("5球目": pitch 5)


def try_hud(out):
    def fn(b):
        gfxtext.BPP = 2
        for top, bot, text in TRY_HUD_WORDS:
            for t in top + bot:
                for y in range(8):
                    for x in range(8):
                        gfxtext._put(b, t * 16, x, y, 3 if (x + y) % 2 else 0)
            draw(b, 0, [top, bot], text, 1, 2, bold=False, gap=0, shadow=True)   # white, dark drop shadow (JP)
    out.setdefault(TRY_HUD, []).append(fn)


# Rookie list menu kanji (BG3 2bpp LZ $AE:8DA7, byte strings with $EE = $2200: kanji slot s = tiles s, s+1 over
# s+2, s+3). Redrawn as a Latin font, letter cell = tile T over T+2, in the slots of the kanji these strings used
# (番打者控え投 are left alone). Strings: (top string offset, English); the bottom string follows it.
ROOKIE_FONT = 0x170DA7
ROOKIE_SLOTS = list(range(0x00, 0x20, 4)) + [0x38, 0x3C, 0x40, 0x44, 0x48, 0x4C, 0x50, 0x54, 0x58, 0x5C, 0x60, 0x64,
                                      0x68, 0x6C, 0x70, 0x74, 0x78, 0x7C, 0x80, 0x84]
ROOKIE_STRINGS = [(0x2E047, "ROOKIE LIST", "center"),       # 新入団の選手一覧
                  (0x2E2D3, "EXIT", "center"),              # 終了
                  (0x2E069, "DELETE ONE PLAYER.", "left"),  # 選手を一人消して下さい
                  (0x2E2B3, "ACTIVE", "left"),              # 出場中
                  (0x2E2C1, "BENCHED", "left"),             # 出場停止
                  (0x2E2DD, "DROP", "left"),                # 消す
                  (0x2E2E7, "DO NOTHING", "left")]          # 何もしない


def _rookie_cells():
    chars = sorted({c for _, t, _ in ROOKIE_STRINGS for c in t} - {" "}) + [" "]
    cells = [s + i for s in ROOKIE_SLOTS for i in (0, 1)]
    assert len(chars) <= len(cells)
    return dict(zip(chars, cells))


def rookie_font(out):
    def fn(b):
        for ch, t in _rookie_cells().items():
            cell_tiles(b, t, t + 2, ch, 1, (0, 3), bpp=2)
    out.setdefault(ROOKIE_FONT, []).append(fn)


def rookie_strings(orig):
    cells, out = _rookie_cells(), {}
    for off, text, align in ROOKIE_STRINGS:
        n = orig[off]
        assert orig[off + 1 + n] == n and len(text) <= n, (hex(off), text)
        text = text.center(n) if align == "center" else text.ljust(n)
        out[off + 1] = bytes(cells[c] for c in text)
        out[off + 2 + n] = bytes(cells[c] + 2 for c in text)
    return out


# League icons (OBJ 4bpp LZ $9F:8DE7, 16x16 = tiles t, t+1 / t+16, t+17): border 8/A, fill 9, kanji B with a C
# highlight on top. Inside cleared to 9, tiny namefont capitals in B / C.
LEAGUE_ICONS = 0x0F8DE7
LEAGUE_ICON_TEXT = {0x6A: "SET", 0x6C: "STD", 0x6E: "VS", 0x80: "TM", 0x82: "PLR",   # 設 勝 対 得 手 (menu bar)
                    0x40: "AVG", 0x42: "HR", 0x44: "RBI", 0x46: "SB",                # 打 本 点 盗 (top 30 keys)
                    0x48: "ERA", 0x4A: "W", 0x4C: "SV", 0x4E: "K",                    # 防 勝 S 振
                    0x60: "PIT", 0x62: "HIT"}                                         # 投 打


def league_icons(out):
    import namefont

    def fn(b):
        gfxtext.BPP = 4
        for t, text in LEAGUE_ICON_TEXT.items():
            ink, x = set(), 0
            for c in text:
                g = namefont.GLYPHS[c]
                ink |= {(x + dx, y) for y, row in enumerate(g[:6]) for dx, p in enumerate(row) if p == "#"}
                x += len(g[0]) + 1
            x0, y0 = (16 - (x - 1)) // 2, 5
            ink = {(px + x0, py + y0) for px, py in ink}
            for X in range(1, 15):
                for Y in range(1, 15):
                    v = 0xB if (X, Y) in ink else 0xC if (X, Y + 1) in ink else 9
                    gfxtext._put(b, (t + X // 8 + 16 * (Y // 8)) * 32, X % 8, Y % 8, v)
    out.setdefault(LEAGUE_ICONS, []).append(fn)


# Title logo (tools/make_logo_sf4.py -> games/sf4/logo.bin). BG1 tiles LZ $9A:D63E (block tile = VRAM tile): the
# map of screen rows 3-11, cols 0-23 (read off VRAM; tile $5D sits in two cells and is left blank). OBJ tiles LZ
# $9C:91B4 = OBJ tiles $100-$1FF, 16x16 sprites (t, t+1 / t+16, t+17): SUPER in the two rows at x 62-141, y 12 / 28;
# the other gold sprites (palette 1) cleared. The purple 4 stays.
TITLE_BG = 0x0D563E
TITLE_OBJ = 0x0E11B4
TITLE_MAP = """
000 000 000 000 000 000 000 000 000 000 000 000 000 000 000 000 000 000 000 000 001 002 003 004
000 000 000 000 000 000 000 000 000 000 000 000 000 000 000 000 000 005 006 007 008 009 00a 000
000 000 000 000 000 000 000 000 000 000 00b 00c 000 00d 00e 00f 010 011 012 013 014 015 016 000
000 000 000 000 017 018 019 01a 01b 000 01c 01d 01e 01f 020 021 022 023 024 025 026 027 028 000
000 000 000 000 029 02a 02b 02c 02d 02e 02f 030 031 032 033 034 035 036 037 038 039 03a 000 000
000 000 000 03b 03c 03d 03e 03f 040 041 042 043 044 045 046 047 048 049 04a 04b 04c 000 000 000
000 000 000 04d 04e 04f 050 051 052 053 054 055 056 057 058 059 05a 05b 05c 05d 05e 000 000 000
000 000 000 05f 060 061 062 063 064 065 066 067 068 069 06a 06b 06c 06d 05d 06e 000 000 000 000
000 000 000 000 000 000 000 000 000 000 000 06f 070 000 071 072 073 074 075 000 000 000 000 000"""
TITLE_SUPER = [[0x102, 0x104, 0x106, 0x108, 0x10A], [0x120, 0x122, 0x124, 0x126, 0x128]]
TITLE_CLEAR = [0x100, 0x10C, 0x10E, 0x12A, 0x12C, 0x12E, 0x140, 0x142]


def title_logo(out):
    data = (Path(__file__).parent / "logo.bin").read_bytes()
    bg, obj = data[:192 * 72], data[192 * 72:]
    cells = [[int(w, 16) for w in row.split()] for row in TITLE_MAP.strip().splitlines()]

    def bgfn(b):
        gfxtext.BPP = 4
        for r, row in enumerate(cells):
            for c, t in enumerate(row):
                if t:
                    for y in range(8):
                        for x in range(8):
                            v = bg[(r * 8 + y) * 192 + c * 8 + x]
                            assert not (t == 0x5D and v), "shared tile $5D must stay blank"
                            gfxtext._put(b, t * 32, x, y, v)

    def objfn(b):
        gfxtext.BPP = 4
        for t in TITLE_CLEAR:
            for q in (0, 1, 16, 17):
                b[(t - 0x100 + q) * 32:(t - 0x100 + q + 1) * 32] = bytes(32)
        for sr, row in enumerate(TITLE_SUPER):
            for sc, t in enumerate(row):
                for Y in range(16):
                    for X in range(16):
                        tile = t - 0x100 + X // 8 + 16 * (Y // 8)
                        gfxtext._put(b, tile * 32, X % 8, Y % 8, obj[(sr * 16 + Y) * 80 + sc * 16 + X])
    out.setdefault(TITLE_BG, []).append(bgfn)
    out.setdefault(TITLE_OBJ, []).append(objfn)


# Umpire calls (BG3 2bpp LZ $A7:BDCA at tile $100; byte-string templates $84:9022.., 3 rows each): pictures
# (first tile, width in tiles, English), ink 1 outlined in 2 on 0. フォアボール = prefix + ボール becomes BALL FOUR
# (template rows swapped); デッドボール = DEAD + BALL.
UMP_CALLS = 0x13BDCA
UMP_PICS = [(0x00, 6, "TIME"), (0x12, 5, "BALL"), (0x21, 8, "STRIKE"), (0x39, 5, "DEAD"), (0x48, 11, "STRIKEOUT"),
            (0x69, 5, "FOUR")]   # タイム ボール ストライク デッド バッターアウト フォア
UMP_FOUR_ROWS = [0x21080, 0x2108B, 0x21096]   # フォアボール rows: len 10, prefix 5 + ボール 5


def ump_calls(out):
    def fn(b):
        gfxtext.BPP = 2
        for first, w, text in UMP_PICS:
            rows = [[first + r * w + c for c in range(w)] for r in range(3)]
            for t in sum(rows, []):
                b[t * 16:t * 16 + 16] = bytes(16)
            for bold, gap in ((True, 1), (False, 1), (True, 0)):   # roomiest style that fits
                if len(gfxtext.text_mask(text, bold=bold, gap=gap)[0]) + 2 <= 8 * w:
                    break
            draw(b, 0, rows, text, 1, 2, bold=bold, gap=gap)
    out.setdefault(UMP_CALLS, []).append(fn)


def ump_templates(orig):
    out = {}
    for at in UMP_FOUR_ROWS:
        row = orig[at + 1:at + 11]
        assert orig[at] == 10 and row[5:] in (bytes(range(0x12, 0x17)), bytes(range(0x17, 0x1C)),
                                              bytes(range(0x1C, 0x21))), hex(at)
        out[at + 1] = row[5:] + row[:5]
    return out


def kana_font(out):
    """Kana font codes 0-79 redrawn as kana.ENGLISH (8x16 cells, ink 1, shadow 3 on 0)."""
    import kana

    def fn(b):
        for c, ch in enumerate(kana.ENGLISH):
            cell_tiles(b, 2 * c, 2 * c + 1, ch, 1, (0, 3), bpp=2)
    out.setdefault(kana.FONT, []).append(fn)


def edits(orig):
    out, metas = {}, {}
    headers(orig, out, metas)
    labels(orig, out, metas)
    team_plates(out)
    team_plates(out, STAD_CARD, STAD_CARD_NAMES, (1, 3))
    stadium_plates(out)
    stadium_desc(out, metas)
    game_font(out)
    hud_font(out)
    opt_values(out)
    banners(out)
    league_set(out)
    kana_font(out)
    try_kanji(out)
    try_hud(out)
    rookie_font(out)
    league_icons(out)
    title_logo(out)
    ump_calls(out)
    all_star(out)
    for dsrc, meta in metas.items():
        def defs(b, meta=meta):
            b[:] = meta.defs
        out.setdefault(dsrc, []).append(defs)
    return out
