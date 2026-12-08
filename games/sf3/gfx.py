"""SF3 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf3.py.

edits(orig) -> {source offset of an LZ block: edit function, or (function, descriptor offsets)}; the build
recompresses each edited block to expanded ROM and repoints its loaders: `$01:804F` immediates (lzcat.sites3) and
the descriptors of the resumable decompressor `$03:A7ED` (+3 address, +5 bank; logged by tools/lua/lzlog2.lua).
BG maps of menu-type screens come from the metatile expander `$03:A75A` (tools/lua/metalog3.lua): index lists in
raw ROM (8 metatiles per row), 4x4 defs in an LZ block; games/sf2/gfx.py Meta edits them.
Workflow per screen: ppudump -> tools/maprows.py (map) -> find the tiles in work/sf3/lz_blocks (tools/lzdump.py)
-> `tools/gfxtext.py preview` (colours).
"""
from famlz import decompress
from gfxtext import _get, _pixels, _put, draw, erase
from sf2mod import load

Meta, span, own_rect = load("gfx").Meta, load("gfx").span, load("gfx").own_rect   # SF2's metatile map editor


def lorom(addr):
    return (addr >> 16 & 0x7F) << 15 | addr & 0x7FFF


# ---- main menu: BG1 tiles LZ $8D:C551 (desc $03:BC15, tile n at n*32), defs LZ $9D:AD63 (desc $03:BC6D) -> $7F:0200,
# index $1F:BD60 (8 x 8 metatiles). Header メニューを選んで下さい = tiles $01-$2A on rows 1-2, cols 5-26 (two blank
# cells in row 1): glyph 5, shadow 6, on 0. English: rows 1-2, cols 5-25 get tiles $01-$2A row-major.
MENU_TILES, MENU_DEFS, MENU_IDX = 0x06C551, 0x0EAD63, 0x0FBD60
MENU_DESC = {MENU_TILES: [0x1BC15], MENU_DEFS: [0x1BC6D]}
# Metas edited with one index list assert each edited metatile is used once there; another list that shares the
# defs block (team select / DH screen) must be passed too: list them all in HEADERS rows of the same defs.


def header(meta, row, c0, c1, pool, clear=(4, 27), s=0):
    """A 2-row header strip of screen s: cols clear on rows row, row+1 -> blank, then c0..c1 get tiles from pool
    (a list: taken tiles are removed) row-major. Returns the rect's entries for draw()."""
    tiles = pool if isinstance(pool, list) else list(pool)
    assert len(tiles) >= 2 * (c1 - c0 + 1), "pool too small"
    for h in (0, 1):
        for c in range(clear[0], clear[1] + 1):
            meta.set(s, row + h, c, tiles.pop(0) if c0 <= c <= c1 else 0)
    return meta.rect(s, row, c0, row + 1, c1)


# Screen headers "Xを選んで下さい" in one style (2 tile rows, glyph + drop shadow on 0): each header's tiles are
# re-laid row-major over cols c0..c1 (the original leaves blank cells inside) and redrawn.
# (name, tiles LZ, defs LZ, index list, row, c0, c1, tile pool, glyph, shadow, English)
HEADERS = [
    ("menu", MENU_TILES, MENU_DEFS, MENU_IDX, 1, 5, 25, span(0x01, 0x2A), 5, 6, "MENU SELECT"),
    ("team", 0x07A761, 0x0ECD12, 0x0FBE60, 1, 7, 24, span(0x01, 0x25), 1, 10, "TEAM SELECT"),
    # optional last field: the cols cleared (default 4-27)
    ("edit", 0x091A7D, 0x0F20A4, 0x0FC5E0, 2, 6, 25, span(0x01, 0x37), 2, 3, "EDIT TEAM SELECT", (2, 29)),
]
DESCRIPTORS = {**MENU_DESC, 0x07A761: [0x0D771], 0x0ECD12: [0x0D79A], 0x0CC3F3: [0x18318]}


def headers(orig):
    """{src: [edit fns]} for every header; metas are shared per defs block."""
    out, metas = {}, {}
    for name, tsrc, dsrc, idx, row, c0, c1, pool, glyph, shadow, text, *clear in HEADERS:
        meta = metas.setdefault(dsrc, Meta(orig, (idx,), bytearray(decompress(orig, dsrc)[0])))
        rect = header(meta, row, c0, c1, list(pool), *clear)

        def tiles(b, rect=rect, pool=pool, glyph=glyph, shadow=shadow, text=text):
            for t in pool:
                erase(b, 0, [[t]], glyph=(glyph, shadow), bg=0)
            draw(b, 0, rect, text, fill=glyph, outline=shadow, shadow=True)
        out.setdefault(tsrc, []).append(tiles)
    for dsrc, meta in metas.items():
        def defs(b, meta=meta):
            b[:] = meta.defs
        out.setdefault(dsrc, []).append(defs)
    return out


# Team name plates (team select, VS bar): BG3 2bpp LZ $99:C3F3, team k = tiles 12k.. (6 top, 6 bottom), 48x16,
# fill 3 outlined 1 on 0, as SF2's captions. Plate order (not the team ids): as read off the original block.
TEAM_PLATES = 0x0CC3F3
TEAM_NAMES = ["ALL/PACIFIC", "ALL/CENTRAL", "DRAGONS", "CARP", "SWALLOWS", "BUFFALOES", "GIANTS", "BAYSTARS",
              "LIONS", "BLUE WAVE", "MARINES", "FIGHTERS", "TIGERS", "HAWKS", "NAMCO/STARS",
              "RUNNERS",    # アッシーズ (as SF2)
              "SLUGGERS",   # カットバス (as SF2: かっとばす)
              "JOKERS"]     # ウケローズ (ウケる: get laughs)


def team_plates(orig):
    caption_px = load("gfx").caption_px

    def fn(b):
        for k, text in enumerate(TEAM_NAMES):
            px = caption_px(text)
            for h in (0, 1):
                for c in range(6):
                    o = (12 * k + h * 6 + c) * 16
                    for y in range(8):
                        row = px[h * 8 + y][c * 8:c * 8 + 8]
                        b[o + 2 * y] = sum((v & 1) << (7 - x) for x, v in enumerate(row))
                        b[o + 2 * y + 1] = sum((v >> 1) << (7 - x) for x, v in enumerate(row))
    return {TEAM_PLATES: [fn]}


# Common sprite sheet (LZ $98:CF19, OBJ tile n at n*32; site 0x00DACD + desc $03:BDCB): order-screen plates.
# 先攻 / 後攻: 16x32 (tiles $24,$26 / $28,$2A stacked), DH有 / DH無: 48x16 ($C6 / $CC). Ink b (shade c) on 9.
SPR_SHEET = 0x0C4F19
SPR_DESC = {SPR_SHEET: [0x1BDCB]}


def _letters(b, rows, text, ink, x0, y0):
    """namefont capitals (6 px tall) at rect pixel (x0, y0), left to right."""
    import namefont
    where = {(px, py): (t * 32, x, y) for px, py, t, x, y in _pixels(rows)}
    for c in text:
        g = namefont.GLYPHS[c]
        for yy, row in enumerate(g[:6]):
            for dx, p in enumerate(row):
                if p == "#":
                    _put(b, *where[x0 + dx, y0 + yy], ink)
        x0 += len(g[0]) + 1


def _width(text):
    import namefont
    return sum(len(namefont.GLYPHS[c][0]) for c in text) + len(text) - 1


def _wipe(b, rows, glyph, bg, x0, y0, x1, y1):
    for px, py, t, x, y in _pixels(rows):
        if x0 <= px <= x1 and y0 <= py <= y1 and _get(b, t * 32, x, y) in glyph:
            _put(b, t * 32, x, y, bg)


def order_plates(orig):
    def fn(b):
        for top, word in ((0x24, "AWAY"), (0x28, "HOME")):
            rows = [[top, top + 1], [top + 0x10, top + 0x11], [top + 2, top + 3], [top + 0x12, top + 0x13]]
            _wipe(b, rows, (0xB, 0xC), 9, 2, 2, 13, 29)
            for i, c in enumerate(word):
                _letters(b, rows, c, 0xB, 8 - (_width(c) + 1) // 2, 3 + 7 * i)
        for first, text in ((0xC6, "DH ON"), (0xCC, "NO DH")):
            rows = [[first + d for d in range(6)], [first + 0x10 + d for d in range(6)]]
            _wipe(b, rows, (0xB, 0xC), 9, 6, 2, 41, 12)
            _letters(b, rows, text, 0xB, 24 - (_width(text) + 1) // 2, 5)
    return {SPR_SHEET: [fn]}


DESCRIPTORS.update(SPR_DESC)


# ---- stadium select: mode 2, BG1 4bpp tiles LZ $90:8000 (desc $01:D8FD, tile n at n*32), raw defs $1D:B846, index
# $1F:C8E0 (7 rows). Header 球場を選んで下さい rows 1-2 (tiles $01-$23; glyph 7, shadow b on 0). Name boxes rows 4-5,
# cols 3-14 / 17-28 (glyph 7, shadow f on b); the left one repeats tile $2F (v-flipped), so it gets spare $23.
STAD_TILES, STAD_DEFS, STAD_IDX = 0x080000, 0x0EB846, 0x0FC8E0
DESCRIPTORS[STAD_TILES] = [0x0D8FD]
STADIUMS = ["YUMMY DOME",   # うまかドーム: うまか = "tasty" in Hakata dialect (Fukuoka Dome)
            "HARBORSIDE"]   # みなとのよこ: "next to the harbour" (Yokohama Stadium)


def stadium(orig):
    n = max(orig[STAD_IDX + 2 * k] | orig[STAD_IDX + 2 * k + 1] << 8 for k in range(56)) + 1
    meta = Meta(orig, (STAD_IDX,), bytearray(orig[STAD_DEFS:STAD_DEFS + n * 32]))
    head = header(meta, 1, 8, 24, span(0x01, 0x23))
    names = [own_rect(meta, 0, 4, 5, 3, 14, span(0x27, 0x32) + span(0x3F, 0x49), [0x23]),
             own_rect(meta, 0, 4, 5, 17, 28, span(0x33, 0x3E) + span(0x4A, 0x55), [])]

    def tiles(b):
        for t in span(0x01, 0x23):
            erase(b, 0, [[t]], glyph=(7, 0xB), bg=0)
        draw(b, 0, head, "STADIUM SELECT", fill=7, outline=0xB, shadow=True, bold=False)   # bold won't fit 17 cols
        for (rect, copies), text in zip(names, STADIUMS):
            for new, old in copies:
                b[new * 32:new * 32 + 32] = b[old * 32:old * 32 + 32]
            erase(b, 0, rect, glyph=(7, 0xF), bg=0xB)
            draw(b, 0, rect, text, fill=7, outline=0xF, shadow=True, bold=False)
    return {STAD_TILES: [tiles]}, {STAD_DEFS: bytes(meta.defs)}


# ---- pitcher select / batting order: one BG1 map (32x64), tiles LZ $93:F5C0 (tile n at n*32), defs LZ $9E:D6A1,
# index lists $1F:B070 (screen 0, map rows 4+) and $1F:B0F0 (screen 1, rows 36+). Headers 先発投手を選んで下さい
# (rows 4-5, tiles $01-$2B) and 打順を決めて下さい (rows 36-37: $4B-$60 plus shared を んで下さい tiles); glyph 1,
# shadow a on 0. Both get private tiles from the union.
PL_TILES, PL_DEFS, PL_IDX = 0x09F5C0, 0x0F56A1, (0x0FB070, 0x0FB0F0)
# Hand marks: BG3 2bpp LZ $9C:C634 (tile n at n*16), 8x16 glyphs over tiles t (top) / t+1: 右 $E0, 左 $E2, 両 $E4,
# 下 $E6 (underhand, after 右).
HAND_SHEET = 0x0E4634
HANDS = {0xE0: "R", 0xE2: "L", 0xE4: "S", 0xE6: "U"}
# Substitution menu items in the same sheet: 64x16 images, tiles g..g+7 over g+8..g+15, colour 1 on 0.
SUB_ITEMS = {0x90: "PINCH HIT", 0xA0: "PINCH RUN", 0xB0: "RELIEF", 0xC0: "FIELD CHANGE", 0xD0: "END"}


def _item_px(text):
    return _word16(text, 64)


def _put64x16(b, g, px):
    for h in (0, 1):
        for c in range(8):
            t = g + 8 * h + c
            for y in range(8):
                b[t * 16 + 2 * y] = sum(v << (7 - x) for x, v in enumerate(px[8 * h + y][8 * c:8 * c + 8]))
                b[t * 16 + 2 * y + 1] = 0


def pitcher_lineup(orig):
    meta = Meta(orig, PL_IDX, bytearray(decompress(orig, PL_DEFS)[0]))
    pool = span(0x01, 0x2B) + span(0x4B, 0x60)
    rects = [(header(meta, 0, 8, 23, pool, s=0), "PITCHER SELECT"), (header(meta, 0, 8, 22, pool, s=1), "BATTING ORDER")]

    def tiles(b):
        for t in span(0x01, 0x2B) + span(0x4B, 0x60):
            erase(b, 0, [[t]], glyph=(1, 0xA), bg=0)
        for rect, text in rects:
            draw(b, 0, rect, text, fill=1, outline=0xA, shadow=True, bold=False)

    def defs(b):
        b[:] = meta.defs

    def hands(b):
        glyph = load("text").glyph
        for t, ch in HANDS.items():
            rows = [r | r >> 1 for r in glyph(ch)]   # bold, like the kanji strokes
            b[t * 16:t * 16 + 32] = bytes(v for r in rows for v in (r, 0))
        for g, text in SUB_ITEMS.items():
            _put64x16(b, g, _item_px(text))
        from namefont import render
        for first, s, x0 in (([0x1A], "HR", 0), ([0x1B, 0x1C], "RBI", 1), ([0x1D, 0x1E], "ERA", 1)):   # its copy of
            # the HUD font (bench panel, relief list)
            assert not any(b[0x1E * 16:0x1F * 16]) or s != "ERA"
            img = render(s, x0)
            for k, t in enumerate(first):
                b[t * 16:t * 16 + 16] = img[k * 16:k * 16 + 16]
    return {PL_TILES: [tiles], PL_DEFS: [defs], HAND_SHEET: [hands]}


# ---- in-game HUD: BG3 2bpp font LZ $9B:99EE (tile n at n*16, colour 1), written by bank $04 code into a map buffer.
# Batter panel ($04:8A36): 本 $1A after the HR count, 打点 $1B $1C after the RBIs. Pitcher panel ($04:8AFB): 防 $1D at
# +0, ERA digits +2..+8 -> digits one cell right, ERA over $1D (+0) and blank $CE (+2) (stub in bank $04's free space).
# Inning ($04:B7E8): 8x16 digits, then 回 ($24/$25) + 表 ($26/$27) or 裏 ($28/$29) -> TOP over 回+表; the 裏 branch
# gets blank pair $CC/$CD in place of 回: BOT.
GAME_FONT = 0x0D99EE
DESCRIPTORS[GAME_FONT] = [0x1BBC0]   # second loader ($03:BBC0): sub/relief menu reloads the font
ERA_STUB = 0x0276F1   # $04:F6F1, start of a 2319-byte $FF run
GAME_CODE = [
    (0x023852, "24", "cc", "裏 branch: 回 -> tiles $CC/$CD (left half of BOT)"),
    (0x020AFE, "a91d20990000", "20f1f6eaeaea", "防 -> JSR $F6F1 (the stub) + 3 NOP"),
    (ERA_STUB, "ff" * 13, "a91d20990000a9ce20990200" + "60", "stub: $1D at +0, $CE at +2, RTS"),
    # relief list (fielding side, HAND_SHEET font) 防 at +$40,X with a blank at +$42 -> ERA over $1D + $1E (blank
    # there; that sheet's $CE is FIELD CHANGE)
    (0x0227CC, "a91d209d4000", "20f0ffeaeaea", "relief 防 -> JSR $FFF0 + 3 NOP"),
    (0x027FF0, "ff" * 13, "a91d209d4000a91e209d4200" + "60", "stub: $1D at +$40, $1E at +$42, RTS"),
] + [(off, f"99{o:02x}00", f"99{o + 2:02x}00", "ERA digit one cell right")
     for off, o in ((0x020B16, 8), (0x020B1B, 6), (0x020B21, 4), (0x020B26, 2), (0x020B47, 2), (0x020B4D, 4),
                    (0x020B55, 6), (0x020B5D, 8), (0x020B65, 2), (0x020B6D, 4), (0x020B73, 6), (0x020B7B, 8))]


def _word16(text, width=16):
    """width x 16 pixels: namefont capitals doubled in height, centred."""
    import namefont
    w = sum(len(namefont.GLYPHS[c][0]) for c in text) + len(text) - 1
    assert w <= width, text
    px = [[0] * width for _ in range(16)]
    x = (width - w + 1) // 2
    for c in text:
        g = namefont.GLYPHS[c]
        for y, row in enumerate(g[:6]):
            for dx, p in enumerate(row):
                if p == "#":
                    px[2 + 2 * y][x + dx] = px[3 + 2 * y][x + dx] = 1
        x += len(g[0]) + 1
    return px


def _put8x16(b, top, px, x0):
    """Columns x0..x0+7 of a 16-row image -> tiles top (rows 0-7) and top+1 (rows 8-15), colour 1."""
    for h in (0, 1):
        for y in range(8):
            row = px[h * 8 + y][x0:x0 + 8]
            b[(top + h) * 16 + 2 * y] = sum(v << (7 - x) for x, v in enumerate(row))
            b[(top + h) * 16 + 2 * y + 1] = 0


def hud(orig):
    from namefont import render

    def font(b):
        for first, s, x0 in (([0x1A], "HR", 0), ([0x1B, 0x1C], "RBI", 1), ([0x1D, 0xCE], "ERA", 1)):
            img = render(s, x0)
            for k, t in enumerate(first):
                b[t * 16:t * 16 + 16] = img[k * 16:k * 16 + 16]
        for left, right, word in ((0x24, 0x26, "TOP"), (0xCC, 0x28, "BOT")):
            px = _word16(word)
            _put8x16(b, left, px, 0)
            _put8x16(b, right, px, 8)
    raw = {}
    for off, old, new, why in GAME_CODE:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        assert orig[off:off + len(old)] == old, f"{off:#x} ({why}): original bytes differ"
        raw[off] = new
    return {GAME_FONT: [font]}, raw


# ---- umpire banners: BG3 2bpp block LZ $9A:C580 at BG3 tile $100 (block tile n = byte n of a string), drawn by
# LDA #string / LDX #map position / JSL $81:9AB3 (length-prefixed tile bytes, attribute in $EE). 3 rows each.
# New strings go to bank $04 free space after the ERA stub; tiles = umpire.py's style redrawn into $00-$BC.
# Rows 10-12 banners are cleared over cols 10-21 (12 blanks, $04:8CD3), so they may widen to 12 cols; OUT / SAFE /
# FOUL (rows 13-15) keep their original columns.
BANNER_BLOCK = 0x0D4580
BANNER_STR = 0x027700   # $04:F700
BANNERS = [  # (LDA sites of the 3 rows, max cols, first col if fixed, text)
    ((0x020C5E, 0x020C68, 0x020C72), 12, None, "STRIKE"),         # ストライク
    ((0x020CB3, 0x020CBD, 0x020CC7), 12, None, "BALL"),           # ボール
    ((0x020D1A, 0x020D24, 0x020D2E), 12, None, "STRIKEOUT"),      # バッターアウト
    ((0x020D3E, 0x020D48, 0x020D52), 12, None, "BALL FOUR"),      # フォアボール
    ((0x020D62, 0x020D6C, 0x020D76), 12, None, "HIT BY PITCH"),   # デッドボール
    ((0x020D86, 0x020D90, 0x020D9A), 12, None, "TIME"),           # タイム
    ((0x022B6E, 0x022B78, 0x022B82), 5, 13, "OUT"),               # アウト
    ((0x022BAD, 0x022BB7, 0x022BC1), 5, 13, "SAFE"),              # セーフ
    ((0x022BEC, 0x022BF6, 0x022C00), 7, 12, "FOUL"),              # ファール
]
BANNER_SLOTS = 0xBD   # block tiles $00-$BC are the Japanese banners' (the checkered $C0+ set is something else)


def _banner_img(text, cap, cols):
    """The widest stretch <= cap that fits cols (bold first, then tighter / thin letters)."""
    import umpire
    for bold, gap in ((True, 2), (True, 1), (False, 2), (False, 1), (False, 0)):
        xs = cap
        while xs >= 1.0:
            img, w = umpire._img(text, xs, bold, gap)
            if w <= cols * 8:
                return img, w
            xs = round(xs - 0.05, 2)
    raise AssertionError(f"banner {text!r} wider than {cols} cols")


def _banner_layout():
    """(tiles, [(sites, cols, col0, 3 rows of tile numbers)]) at the widest stretch whose tiles fit the slots."""
    for xs in (1.5, 1.4, 1.3, 1.2, 1.1, 1.0):
        index, out = {bytes(16): 0}, []   # tile 0 = blank
        for sites, cols, col0, text in BANNERS:
            img, w = _banner_img(text, xs, cols)
            n = (w + 7) // 8
            x0 = (n * 8 - w) // 2
            rows = []
            for r in range(3):
                row = []
                for c in range(n):
                    data = bytearray(16)
                    for y in range(8):
                        for x in range(8):
                            v = img.get((c * 8 + x - x0, r * 8 + y), 0)
                            data[2 * y] |= (v & 1) << (7 - x)
                            data[2 * y + 1] |= (v >> 1) << (7 - x)
                    row.append(index.setdefault(bytes(data), len(index)))
                rows.append(row)
            out.append((sites, cols, col0, rows))
        if len(index) <= BANNER_SLOTS:
            return list(index), out
    raise AssertionError("banners do not fit")


def banners(orig):
    tiles, layout = _banner_layout()
    raw, at = {}, BANNER_STR
    for sites, cols, col0, rows in layout:
        n = len(rows[0])
        for site, row in zip(sites, rows):
            assert orig[site] == 0xA9 and orig[site + 3] == 0xA2 and orig[site + 6:site + 10] == bytes.fromhex("22b39a81")
            pos = orig[site + 4] | orig[site + 5] << 8
            ocol = (pos % 64) // 2
            col = col0 if col0 is not None else 10 + (12 - n) // 2
            assert col0 is None or n <= cols
            raw[site + 1] = (0x8000 | at & 0x7FFF).to_bytes(2, "little")
            raw[site + 4] = (pos - 2 * ocol + 2 * col).to_bytes(2, "little")
            raw[at] = bytes([n] + row)
            at += 1 + n
    assert all(b == 0xFF for b in orig[BANNER_STR:at]), "banner strings: region not free"

    def fn(b):
        for t in range(BANNER_SLOTS):
            b[t * 16:t * 16 + 16] = tiles[t] if t < len(tiles) else bytes(16)
    return {BANNER_BLOCK: [fn]}, raw


def cells_text(base, text, ncols, fill, outline, bold=False, align="center"):
    """Draw text (centred) over a 2-row strip of ncols copies of the 4bpp tile `base` (32 bytes); returns the 2*ncols
    cell images (row-major), None for cells left as base."""
    tmp = bytearray(base * (2 * ncols))
    rect = [list(range(ncols)), list(range(ncols, 2 * ncols))]
    draw(tmp, 0, rect, text, fill=fill, outline=outline, shadow=True, bold=bold, align=align)
    return [None if tmp[k * 32:k * 32 + 32] == base else bytes(tmp[k * 32:k * 32 + 32]) for k in range(2 * ncols)]


def relabel(meta, tiles, s, cells, pool, raw):
    """cells = {(row, col): image or None}: None -> the blank tile `pool.blank`; images get pool tiles (deduplicated).
    Each cell's metatile gets a private copy first (meta.own; index edits into raw)."""
    for (r, c), img in cells.items():
        o, b = meta.own(s, r, c)
        raw[o] = b
        if img is None:
            meta.set(s, r, c, pool["blank"])
            continue
        if img not in pool["seen"]:
            pool["seen"][img] = pool["free"].pop(0)
            tiles.append((pool["seen"][img], img))
        meta.set(s, r, c, pool["seen"][img])


# ---- edit mode menu: BG1 4bpp tiles LZ $92:E939 (tile n at n*32), defs LZ $9B:DCE0 (shared by the edit screens),
# index $1D:EB02. Six buttons, label area rows r, r+1 x cols 3-12 / 19-28; glyph 2, shadow 3 over the 1/0 checker
# tile $05. Label tiles $08-$4E (選手 and 変更 are shared between buttons, so cells get private metatiles).
EDIT_TILES, EDIT_DEFS, EDIT_IDX = 0x096939, 0x0DDCE0, 0x0EEB02
EDIT_BUTTONS = [(11, 3, "SCOUT"), (11, 19, "GROWTH"),     # 選手発掘 / 成長選手 (players who improved)
                (16, 3, "ORDER"), (16, 19, "RESET"),      # 打順変更 / チーム初期化
                (21, 3, "RENAME"), (21, 19, "EXIT")]      # 選手名変更 / 終了


# Edit-mode title plates: OBJ sheet LZ $9B:8000 (16 tiles wide, 4bpp; block tile k = OBJ tile $A0 + k), plate p =
# tile rows 4p..4p+3 (128x32): エディットモード, 打順変更, 名前変更. Text glyph 6, shadow 1 on a 2/0 checker inside
# x 9-100, y 8-23.
PLATE_SHEET = 0x0D8000
# 128x32 title plates (OBJ sheets 16 tiles wide, plate p = tile rows 4p..4p+3): edit mode; score book (チーム別勝敗
# 球場別勝敗 打撃データ 守備データ; 全日程終了 前回の結果 野球殿堂).
PLATES = {PLATE_SHEET: ["EDIT MODE", "LINEUP", "RENAME"],
          0x0CD091: ["BY TEAM", "BY STADIUM", "BATTING", "PITCHING"],
          0x0CF532: ["SEASON OVER", "LAST LEAGUE", "HALL OF FAME"],
          0x0D2F28: ["STANDINGS", "HEAD TO HEAD", "TEAM STATS", "PLAYOFF"]}   # リーグ戦順位 対戦成績 チーム成績 プレイオフ


def edit_plates(orig):
    def fn(b, texts):
        for p, text in enumerate(texts):
            rows = [[(4 * p + r) * 16 + c for c in range(16)] for r in range(4)]
            for px, py, t, x, y in _pixels(rows):
                if 8 <= px <= 103 and 8 <= py <= 23 and _get(b, t * 32, x, y) in (6, 1):   # ド's dakuten: x 101-102
                    _put(b, t * 32, x, y, 2 if (px + py) % 2 == 0 else 0)
            draw(b, 0, rows, text, fill=6, outline=1, shadow=True, bold=False, dx=-9)
    return {sheet: [lambda b, texts=texts: fn(b, texts)] for sheet, texts in PLATES.items()}


# Edit screens' BG3 font (LZ $9B:9151, 2bpp, 8x16 glyphs over tiles t / t+1): roster prefixes 先 (starter) $A8,
# 抑 (closer) $AA, 代 (bench) $AC -> S, C, B in the edit-name font's style.
EDIT_FONT = 0x0D9151
EDIT_PREFIX = {0xA8: "S", 0xAA: "C", 0xAC: "B"}


def edit_font3(orig):
    import editfont

    def fn(b):
        for t, ch in EDIT_PREFIX.items():
            b[t * 16:t * 16 + 32] = editfont.glyph_tiles(ch)
    return {EDIT_FONT: [fn]}


# ---- scouting profile (BG3, edit font block, glyphs in editfont.PROFILE). Hometown = prefecture table $05:ADA2
# (8 codes x 48, read by $05:AA36); English names need 9, so the table moves to bank $05 free space with a 16-byte
# stride (JSR to a DEC/ASLx4/TAX stub) and the copy loop runs 9 codes.
PREFS = ["Hokkaido", "Aomori", "Iwate", "Akita", "Miyagi", "Yamagata", "Fukushima", "Ibaraki", "Tochigi", "Gunma",
         "Saitama", "Chiba", "Tokyo", "Kanagawa", "Niigata", "Toyama", "Ishikawa", "Fukui", "Yamanashi", "Nagano",
         "Gifu", "Shizuoka", "Aichi", "Mie", "Shiga", "Kyoto", "Osaka", "Hyogo", "Nara", "Wakayama", "Tottori",
         "Shimane", "Okayama", "Hiroshima", "Yamaguchi", "Tokushima", "Kagawa", "Ehime", "Kochi", "Fukuoka", "Saga",
         "Nagasaki", "Kumamoto", "Oita", "Miyazaki", "Kagoshima", "Okinawa", "Awaji Is."]   # last: あわじしま
PREF_STUB = 0x02EF00    # $05:EF00, in a 4431-byte $FF run from $05:EEB1
PREF_TABLE = 0x02EF10
PROFILE_CODE = [
    (0x02AA2A, "3a0a0a0aaa", "2000efeaea", "index -> JSR $EF00 (16-byte stride)"),
    (0x02AA31, "a90800", "a90900", "9 codes per hometown"),
    (0x02AA36, "bfa2ad85", "bf10ef85", "table -> $05:EF10"),
    (PREF_STUB, "ff" * 7, "3a0a0a0a0aaa60", "DEC, ASL x4, TAX, RTS"),
    (0x02B007, "a9d422", "a9e822", "bats suffix 打 -> glyph $E8"),
    (0x02B130, "a9d422", "a9f822", "打点 -> glyph $F8"),
    (0x02B1F5, "a9e422", "a9ec22", "防御率 tail -> glyph $EC"),
]


def profile(orig):
    import editfont
    raw = {}
    for off, old, new, why in PROFILE_CODE:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        assert orig[off:off + len(old)] == old, f"{off:#x} ({why}): original bytes differ"
        raw[off] = new
    assert len(PREFS) == 48 and all(len(p) <= 9 for p in PREFS)
    table = b"".join(bytes(editfont.code(c) for c in p.ljust(16)) for p in PREFS)
    assert orig[PREF_TABLE:PREF_TABLE + len(table)] == b"\xff" * len(table)
    raw[PREF_TABLE] = table
    return {}, raw


def label_only_tiles(orig, defs, idxs, cells):
    """Tiles that only the given (screen, row, col) cells reference among all metatiles of defs, screen s = index
    list idxs[s] (other edit screens use the same defs and tile block)."""
    where = {}
    for s, idx in enumerate(idxs):
        for k in range(64):
            m = orig[idx + 2 * k] | orig[idx + 2 * k + 1] << 8
            for i in range(16):
                where.setdefault((m, i), set()).add((s, (k // 8) * 4 + i // 4, (k % 8) * 4 + i % 4))
    lab, other = set(), set()
    for m in range(len(defs) // 32):
        for i in range(16):
            t = (defs[m * 32 + 2 * i] | defs[m * 32 + 2 * i + 1] << 8) & 0x3FF
            w = where.get((m, i), set())
            (lab if w and w <= cells else other).add(t)
    return sorted(lab - other)


# Edit sub-screen headers on the same tiles/defs (index lists every $80 from $1D:EB02): 選手を決めて下さい (scout list,
# $1D:EB82, rows 1-2) and 地域を選んで下さい (region, $1D:EE82 = map rows 32+, rows 2-3); text cells over the checker
# tile $05, the rest of cols 4-27 -> tile 0 (transparent), as the originals.
EDIT_HEADERS = [(1, 0x0EEB82, 1, 6, 25, "PLAYER SELECT"), (2, 0x0EEE82, 2, 6, 25, "REGION SELECT"),
                (3, 0x0EEE02, 4, 6, 25, "RESET THIS TEAM?")]   # チームを初期化します (s, idx, row, c0, c1, text)
GROWTH_IDX = 0x0EED82   # s = 4: 成長選手 grid, map rows 32+ (header rows 3-4 batters, 17-18 pitchers)


# Box labels over the checker tile (s, row, col, ncols, text): scout-list profile 名前 出身 能力 ポジション; growth grid
# 打撃力 長打力 走力 年齢 / 防御力 球速 年齢.
PROFILE_LABELS = [(1, 4, 4, 4, "NAME"), (1, 6, 4, 4, "FROM"), (1, 8, 4, 4, "TYPE"), (1, 8, 19, 5, "POS"),
                  (4, 3, 8, 7, "BATTING"), (4, 3, 16, 5, "POWER"), (4, 3, 22, 5, "SPEED"), (4, 3, 28, 4, "AGE"),
                  (4, 17, 8, 9, "ERA"), (4, 17, 18, 9, "SPEED"), (4, 17, 28, 4, "AGE")]
GROWTH_SEPS = [(r + h, c) for r, cs in ((3, (15, 21, 27)), (17, (17, 27))) for h in (0, 1) for c in cs]   # -> tile 4
# BG1 parts of the BG3 kanji 歳 (row 4, cols 19-20), 投 (row 8, cols 11-12), bats 打 (row 8, cols 15-16) -> box blank
PROFILE_BLANK = [(r + h, c) for r, cs in ((4, (19, 20)), (8, (11, 12, 15, 16))) for h in (0, 1) for c in cs]


def edit_mode(orig):
    tiles_blk = decompress(orig, EDIT_TILES)[0]
    defs = bytearray(decompress(orig, EDIT_DEFS)[0])
    idxs = (EDIT_IDX,) + tuple(idx for _, idx, *_ in EDIT_HEADERS) + (GROWTH_IDX,)
    meta = Meta(orig, idxs, defs)
    base = bytes(tiles_blk[5 * 32:6 * 32])
    cells = {(0, r + h, c0 + c) for r, c0, _ in EDIT_BUTTONS for h in (0, 1) for c in range(10)}
    cells |= {(s, r + h, c) for s, _, r, *_ in EDIT_HEADERS for h in (0, 1) for c in range(4, 28)}
    cells |= {(s, r + h, c0 + c) for s, r, c0, n, _ in PROFILE_LABELS for h in (0, 1) for c in range(n)}
    cells |= {(4, r, c) for r, c in GROWTH_SEPS}
    pool = {"blank": 5, "free": label_only_tiles(orig, defs, idxs, cells), "seen": {}}
    new, raw = [], {}
    for rc in GROWTH_SEPS:
        o, b = meta.own(4, *rc)
        raw[o] = b
        meta.set(4, *rc, 4)
    for r, c0, text in EDIT_BUTTONS:   # one letter per cell: equal letters share tiles (few free tiles)
        imgs = [None] * 20
        first = (10 - len(text)) // 2
        for k, ch in enumerate(text):
            top, bottom = cells_text(base, ch, 1, 2, 3)
            imgs[first + k], imgs[10 + first + k] = top, bottom
        relabel(meta, new, 0, {(r + k // 10, c0 + k % 10): img for k, img in enumerate(imgs)}, pool, raw)
    for s, r, c0, n, text in PROFILE_LABELS:
        relabel(meta, new, s, {(r + k // n, c0 + k % n): img for k, img in enumerate(cells_text(base, text, n, 2, 3))},
                pool, raw)
    relabel(meta, new, 1, {rc: None for rc in PROFILE_BLANK}, pool, raw)
    pool["blank"] = 0   # headers: text over the transparent tile 0 (a checker band behind looked patchy)
    for s, _, r, c0, c1, text in EDIT_HEADERS:
        n = c1 - c0 + 1
        imgs = cells_text(bytes(32), text, n, 2, 3)
        cell_map = {(r + h, c): None for h in (0, 1) for c in range(4, 28)}
        cell_map.update({(r + k // n, c0 + k % n): img for k, img in enumerate(imgs)})
        relabel(meta, new, s, cell_map, pool, raw)

    def tiles(b):
        for t, img in new:
            b[t * 32:t * 32 + 32] = img

    def defs(b):
        b[:] = meta.defs
    return {EDIT_TILES: [tiles], EDIT_DEFS: [defs]}, raw


# ---- score book: BG1 4bpp tiles LZ $99:9BAE, metatile defs LZ $9D:A25A, one index list per page every $80 from
# $1E:BEAE (page 6, the hall of fame, has no BG1 text). Labels: 16x16 kanji over the checker tile 1, glyph 2 / shadow 3.
BOOK_TILES, BOOK_DEFS, BOOK_IDX = 0x0C9BAE, 0x0EA25A, 0x0F3EAE
_WL = [(r, c, n, t) for r in range(4, 26, 3) for c, n, t in ((8, 2, "W"), (13, 2, "L"), (23, 2, "W"), (28, 2, "L"))]
BOOK_LABELS = {   # page: [(row, col, ncols, text)], left-aligned where a column of labels lines up
    1: _WL,       # 勝 敗 by team
    2: [(7, 5, 12, "YUMMY DOME"), (13, 5, 12, "HARBORSIDE"), (19, 5, 12, "TOTAL")]       # 球場別勝敗
       + [(r, 19, 4, "PCT") for r in (7, 13, 19)]
       + [(r, c, n, t) for r in (10, 16, 22) for c, n, t in ((9, 4, "GMS"), (19, 2, "W"), (25, 2, "L"))],
    3: [(7, 2, 6, "AB"), (10, 2, 6, "HITS"), (13, 2, 6, "2B"), (16, 2, 6, "3B"), (19, 2, 6, "HR"),   # 打撃データ
        (22, 2, 6, "AVG"), (7, 17, 8, "SO"), (10, 17, 8, "BB+HBP"), (13, 17, 8, "SB"), (16, 17, 8, "HI SCORE"),
        (22, 17, 8, "RUNS")],
    4: [(7, 2, 8, "INNINGS"), (10, 2, 8, "HITS"), (13, 2, 8, "2B"), (16, 2, 8, "3B"), (19, 2, 8, "HR"),  # 守備データ
        (22, 2, 6, "ERA"), (7, 17, 8, "SO"), (10, 17, 8, "BB+HBP"), (13, 17, 8, "SB"), (16, 17, 6, "CG"),
        (22, 17, 6, "RUNS")],
    5: [(6, 9, 3, "G"), (6, 13, 3, "W"), (6, 17, 3, "L"), (6, 21, 4, "PCT"), (6, 26, 4, "GB")],   # 前回の結果 grid
}


def score_book(orig):
    tiles_blk = decompress(orig, BOOK_TILES)[0]
    defs = bytearray(decompress(orig, BOOK_DEFS)[0])
    idxs = tuple(BOOK_IDX + 0x80 * p for p in range(6))
    meta = Meta(orig, idxs, defs)
    base = bytes(tiles_blk[32:64])
    cells = {(p - 1, r + h, c0 + c) for p, lst in BOOK_LABELS.items() for r, c0, n, _ in lst
             for h in (0, 1) for c in range(n)}
    pool = {"blank": 1, "free": label_only_tiles(orig, defs, idxs, cells), "seen": {}}
    new, raw = [], {}
    for p, lst in BOOK_LABELS.items():
        for r, c0, n, text in lst:
            align = "left" if n >= 6 and c0 in (2, 17) else "center"
            imgs = cells_text(base, text, n, 2, 3, align=align)
            relabel(meta, new, p - 1, {(r + k // n, c0 + k % n): img for k, img in enumerate(imgs)}, pool, raw)

    def tiles(b):
        for t, img in new:
            b[t * 32:t * 32 + 32] = img

    def defs_fn(b):
        b[:] = meta.defs
    return {BOOK_TILES: [tiles], BOOK_DEFS: [defs_fn]}, raw


# ---- options: labels BG1 4bpp tiles LZ $9A:DB76 (desc $01:D9C6), raw defs $1E:8864, index $1F:CC60 (every label
# cell sits in its own metatile, so defs are edited in place); glyph 7, shadow D on 0. Values: 16x16 sprites from the
# OBJ sheet LZ $8D:F49C (desc $01:DA42; sprite t = tiles t, t+1, t+16, t+17), one image per value of n sprites.
OPT_TILES, OPT_DEFS, OPT_IDX, OPT_SHEET = 0x0D5B76, 0x0F0864, 0x0FCC60, 0x06F49C
DESCRIPTORS[OPT_TILES] = [0x0D9C6]
DESCRIPTORS[OPT_SHEET] = [0x0DA42]
OPT_LABELS = [(5, "INNINGS"), (8, "ERRORS"), (11, "GAME TYPE"), (14, "P1 AUTO"), (17, "P2 AUTO"), (20, "SOUND")]
OPT_COLS = (4, 16)   # labels end at col 16 (value boxes from col 17); rows 7 and 10 hold stray glyph parts
OPT_VALUES = {0x24: (2, "ON"), 0x28: (2, "OFF"), 0x2C: (1, ""),          # あり なし 回 (after the innings digit)
              0x40: (4, "NEVER"), 0x48: (4, "SOME"), 0x88: (4, "OFTEN"),  # errors: てっぺき たまには ズタボロ
              0x60: (4, "HITTING"), 0x68: (4, "PITCHING"), 0x80: (4, "CLOSE"),   # 打撃戦 投手戦 白熱戦
              0xA0: (4, "FLD+RUN"), 0xC0: (4, "FIELD"),                # P auto: 守備&走塁 守備のみ
              0xE0: (4, "STEREO"), 0xE8: (4, "MONO")}


def options(orig):
    n = max(orig[OPT_IDX + 2 * k] | orig[OPT_IDX + 2 * k + 1] << 8 for k in range(64)) + 1
    meta = Meta(orig, (OPT_IDX,), bytearray(orig[OPT_DEFS:OPT_DEFS + n * 32]))
    c0, c1 = OPT_COLS
    area = {(r, c) for r in range(5, 22) for c in range(c0, c1 + 1)}
    inside, outside = set(), set()
    for r in range(32):
        for c in range(32):
            ((inside if (r, c) in area else outside)).add(meta.get(0, r, c) & 0x3FF)
    pool = sorted(inside - outside - {0})
    new, seen = [], {}
    for r in range(5, 22):
        for c in range(c0, c1 + 1):
            meta.set(0, r, c, 0)
    for r, text in OPT_LABELS:
        w = c1 - c0 + 1
        for k, img in enumerate(cells_text(bytes(32), text, w, 7, 0xD, align="right")):
            if img is None:
                continue
            if img not in seen:
                seen[img] = pool.pop(0)
                new.append((seen[img], img))
            meta.set(0, r + k // w, c0 + k % w, seen[img])

    def tiles(b):
        for t, img in new:
            b[t * 32:t * 32 + 32] = img

    def sheet(b):
        for t0, (n_spr, text) in OPT_VALUES.items():
            rows = [[t0 + k for k in range(2 * n_spr)], [t0 + 16 + k for k in range(2 * n_spr)]]
            for row in rows:
                for t in row:
                    b[t * 32:t * 32 + 32] = bytes(32)
            if text:
                draw(b, 0, rows, text, fill=1, outline=2, shadow=True, bold=False)
    return {OPT_TILES: [tiles], OPT_SHEET: [sheet]}, {OPT_DEFS: bytes(meta.defs)}


# ---- league intro (ナムコットリーグ): BG2 4bpp tiles LZ $92:8000, defs LZ $9E:909A, index $1F:C1E0; menu text colour F
# on C (no shadow). 続ける（130 試合 0試合消化） / 始めからやる; the digits and 試合消化 are BG3 (edit font codes $C0-$CA).
LG_TILES, LG_DEFS, LG_IDX = 0x090000, 0x0F109A, 0x0FC1E0
LG_LABELS = [(21, 4, 7, "RESUME"), (21, 16, 3, "GMS"), (24, 4, 12, "NEW LEAGUE")]
LG_PLAYED = {0xC0 + 2 * k: ch for k, ch in enumerate(" DONE ")}   # after the games-played digits: "0 DONE"


# League logo ナムコットリーグ: BG1 rows 1-4 x cols 2-29, palette 6 (1-5 yellow -> red, 13 black outline, 14 white rim
# on sky 12) -> NAMCOT LEAGUE, games/sf3/league_logo.bin (256x48 colour indices, 0 = sky) from tools/make_logo_sf3.py.
LG_LOGO_ROWS, LG_LOGO_COLS = range(0, 6), range(1, 31)


def league_logo(blank):
    from pathlib import Path
    px = (Path(__file__).parent / "league_logo.bin").read_bytes()
    assert len(px) == 256 * 48
    assert not any(px[y * 256 + x] for y in range(48) for x in range(256) if x // 8 not in LG_LOGO_COLS)
    out = {}
    for r in LG_LOGO_ROWS:
        for c in LG_LOGO_COLS:
            cell = bytearray(32)
            for y in range(8):
                for x in range(8):
                    _put(cell, 0, x, y, px[(r * 8 + y) * 256 + c * 8 + x] or 12)
            out[r, c] = None if bytes(cell) == blank else bytes(cell)
    return out


def league_intro(orig):
    import editfont
    tiles_blk = decompress(orig, LG_TILES)[0]
    defs = bytearray(decompress(orig, LG_DEFS)[0])
    meta = Meta(orig, (LG_IDX,), defs)
    base = bytes(tiles_blk[0:32])
    cells = {(0, r + h, c0 + c) for r, c0, n, _ in LG_LABELS for h in (0, 1) for c in range(n)}
    cells |= {(0, r, c) for r in LG_LOGO_ROWS for c in LG_LOGO_COLS}
    pool = {"blank": 0, "free": label_only_tiles(orig, defs, (LG_IDX,), cells), "seen": {}}
    new, raw = [], {}
    relabel(meta, new, 0, league_logo(base), pool, raw)
    for r, c0, n, text in LG_LABELS:
        imgs = cells_text(base, text, n, 0xF, 0xC, align="left")
        relabel(meta, new, 0, {(r + k // n, c0 + k % n): img for k, img in enumerate(imgs)}, pool, raw)

    def tiles(b):
        for t, img in new:
            b[t * 32:t * 32 + 32] = img

    def defs_fn(b):
        b[:] = meta.defs

    def font(b):
        for t, ch in LG_PLAYED.items():
            b[t * 16:t * 16 + 32] = editfont.glyph_tiles(ch, shadow=0)   # plain, like the digits
    return {LG_TILES: [tiles], LG_DEFS: [defs_fn], EDIT_FONT: [font]}, raw


# ---- league setup / standings: one 64-wide BG1 map, tiles LZ $9A:E57E, defs LZ $9D:C2D2, index lists $1E:E349 (left:
# setup boxes 6チーム 26回戦(130試合) 9イニング DH制 + table プレイヤー イニシャル) and $1E:E3C9 (right: standings
# 試 勝 敗 勝率 差). Digits are BG3. DH value: length-prefixed edit-font strings なし / あり at $04:D1AD and $04:D426.
LS_TILES, LS_DEFS, LS_IDX = 0x0D657E, 0x0EC2D2, (0x0F6349, 0x0F63C9, 0x0F6449, 0x0F64C9)   # + head to head, team
# stats (得 失 打率 防率 本 -> R RA AVG ERA HR)
LS_LABELS = [(0, 10, 6, 5, "TEAMS"), (0, 14, 6, 6, "RNDS"), (0, 16, 7, 5, "GMS)"), (0, 20, 6, 5, "INN"),
             (0, 24, 3, 6, "DH"), (0, 6, 19, 5, "CTRL"), (0, 6, 25, 5, "NAME"), (1, 6, 22, 4, "PCT"),
             # one-cell letters (71 free tiles only): 試 勝 敗 差 -> G W L GB
             (1, 6, 11, 1, "G"), (1, 6, 15, 1, "W"), (1, 6, 19, 1, "L"), (1, 6, 28, 1, "G"), (1, 6, 29, 1, "B"),
             (3, 6, 9, 1, "R"), (3, 6, 13, 1, "R"), (3, 6, 14, 1, "A"), (3, 6, 16, 4, "AVG"), (3, 6, 21, 4, "ERA"),
             (3, 6, 27, 1, "H"), (3, 6, 28, 1, "R")]
LS_DH = [(0x0251AD, "NO", "ON"), (0x025426, "NO", "ON")]   # なし あり (each "02 c c")


def league_setup(orig):
    import editfont
    tiles_blk = decompress(orig, LS_TILES)[0]
    defs = bytearray(decompress(orig, LS_DEFS)[0])
    meta = Meta(orig, LS_IDX, defs)
    base = bytes(tiles_blk[32:64])
    blank = [(r, c) for r in (6, 7) for c in (12, 16, 20)]   # right halves of 試 勝 敗
    cells = {(s, r + h, c0 + c) for s, r, c0, n, _ in LS_LABELS for h in (0, 1) for c in range(n)}
    cells |= {(1, r, c) for r, c in blank} | {(3, r, 10) for r in (6, 7)}
    pool = {"blank": 1, "free": label_only_tiles(orig, defs, LS_IDX, cells), "seen": {}}
    new, raw = [], {}
    relabel(meta, new, 1, {rc: None for rc in blank}, pool, raw)
    relabel(meta, new, 3, {(r, 10): None for r in (6, 7)}, pool, raw)   # right half of 得
    for c in (*range(19, 24), *range(25, 30)):   # grid line over プレイヤー / イニシャル carried their dakuten
        o, b = meta.own(0, 5, c)
        raw[o] = b
        meta.set(0, 5, c, 8)
    for s, r, c0, n, text in LS_LABELS:
        imgs = cells_text(base, text, n, 2, 3)
        relabel(meta, new, s, {(r + k // n, c0 + k % n): img for k, img in enumerate(imgs)}, pool, raw)
    for off, no, yes in LS_DH:
        assert orig[off:off + 6] == bytes.fromhex("022816020052"), hex(off)
        raw[off] = bytes([2]) + editfont.encode(no)[:2] + bytes([2]) + editfont.encode(yes)[:2]

    def tiles(b):
        for t, img in new:
            b[t * 32:t * 32 + 32] = img

    def defs_fn(b):
        b[:] = meta.defs
    return {LS_TILES: [tiles], LS_DEFS: [defs_fn]}, raw


# ---- title logo (BG2): 4bpp tiles LZ $93:C97D (255), defs LZ $9E:D189 (30), index $1F:BFE0 (rows 0-15 = positions
# 0-31, +$2000 at expansion). games/sf3/logo.bin from tools/make_logo_sf3.py, tiled as SF2's (position k ->
# metatile k+1). The ball keeps its tiles (pixels outside its disc cleared). The intro shows a silhouette of the logo
# on BG1 (tiles LZ $9D:FCCE at tile $200, colour 10 on 14; defs LZ $8E:FE88, index $1F:C2E0 rows 0-15, +$200 at
# expansion): redrawn from the new logo. ($9D:D736 / $1F:C660 next to it is the stadium behind the title.)
LOGO_TILES, LOGO_DEFS, LOGO_INDEX = 0x09C97D, 0x0F5189, 0x0FBFE0
SIL_TILES, SIL_DEFS, SIL_INDEX = 0x0EFCCE, 0x077E88, 0x0FC2E0
LOGO_BALL = [(2, 11), (2, 12), (2, 13), (3, 11), (3, 12), (3, 13)]
BALL_C, BALL_R2 = (101, 24), 10 ** 2
DESCRIPTORS.update({LOGO_TILES: [0x19CEB], LOGO_DEFS: [0x19D2F], SIL_TILES: [0x19C43], SIL_DEFS: [0x19CA5]})


def title_logo(orig):
    import struct
    from pathlib import Path
    import logo
    px, pal, _ = logo.load(Path(__file__).parent / "logo.bin")
    defs = struct.unpack("<480H", decompress(orig, LOGO_DEFS)[0])
    index = struct.unpack("<64H", orig[LOGO_INDEX:LOGO_INDEX + 128])
    assert not any(w & 0x3FF for w in defs[:16])   # metatile 0 = blank (tile 0)

    def word(r, c):
        return defs[index[(r // 4) * 8 + c // 4] * 16 + (r % 4) * 4 + c % 4]

    keep = {cell: word(*cell) for cell in LOGO_BALL}
    kept = {w & 0x3FF for w in keep.values()}
    tiles, index_of, words = logo.tile(px, pal, keep, [t for t in range(1, 256) if t not in kept])

    def in_ball(X, Y):
        return (X - BALL_C[0]) ** 2 + (Y - BALL_C[1]) ** 2 <= BALL_R2

    def tile_edit(b):
        for data, t in index_of.items():
            b[t * 32:t * 32 + 32] = data
        for r, c in LOGO_BALL:   # the ball's cells also hold bits of スーパー: keep the disc only
            w = keep[r, c]
            t, hf, vf = w & 0x3FF, w >> 14 & 1, w >> 15 & 1
            for y in range(8):
                for x in range(8):
                    if not in_ball(c * 8 + (7 - x if hf else x), r * 8 + (7 - y if vf else y)):
                        _put(b, t * 32, x, y, 0)

    def defs_edit(b):
        assert len(b) == 30 * 32
        b[32:] = b"".join(words[(pos // 8) * 4 + i // 4, (pos % 8) * 4 + i % 4].to_bytes(2, "little")
                          for pos in range(32) for i in range(16))

    # silhouette: colour 10 where the logo (or the ball disc) has ink, 14 elsewhere; new metatiles 29-60
    sil_defs = decompress(orig, SIL_DEFS)[0]
    assert len(sil_defs) == 29 * 32
    shape = {(x, y) for y in range(128) for x in range(256) if px[y * 256 + x] and pal[(y // 8) * 32 + x // 8]}
    shape |= {(X, Y) for r, c in LOGO_BALL for Y in range(r * 8, r * 8 + 8) for X in range(c * 8, c * 8 + 8)
              if in_ball(X, Y)}
    sil_tiles, sil_words = {}, {}
    for r in range(16):
        for c in range(32):
            data = bytearray(32)
            for y in range(8):
                for x in range(8):
                    _put(data, 0, x, y, 10 if (c * 8 + x, r * 8 + y) in shape else 14)
            sil_words[r, c] = 0x1C00 | sil_tiles.setdefault(bytes(data), len(sil_tiles))
    assert len(sil_tiles) <= 128, f"silhouette needs {len(sil_tiles)} tiles"   # BG1 tiles $200-$27F; BG3 map at $B000

    def sil_tile_edit(b):
        for data, t in sil_tiles.items():
            b[t * 32:t * 32 + 32] = data

    def sil_defs_edit(b):
        b += b"".join(sil_words[(pos // 8) * 4 + i // 4, (pos % 8) * 4 + i % 4].to_bytes(2, "little")
                      for pos in range(32) for i in range(16))
    raw = {LOGO_INDEX: b"".join((pos + 1).to_bytes(2, "little") for pos in range(32)),
           SIL_INDEX: b"".join((29 + pos).to_bytes(2, "little") for pos in range(32))}
    return {LOGO_TILES: [tile_edit], LOGO_DEFS: [defs_edit], SIL_TILES: [sil_tile_edit],
            SIL_DEFS: [sil_defs_edit]}, raw


DESCRIPTORS[0x0B907D] = [0x1B028]   # newspaper page tiles / defs (games/sf3/paper.py)
DESCRIPTORS[0x0EEF82] = [0x1B06C]


BLOBS = []   # [(raw bytes, [3-byte pointer offsets])]: new raw data the build puts in free space (comics' defs)


def edits(orig):
    """({src: edit fn} for LZ blocks (several edits of one block run in order), {offset: bytes} raw ROM edits)."""
    from paper import paper
    from comics import comics
    fns, raw = {}, {}
    BLOBS.clear()
    for part in (headers, team_plates, order_plates, stadium, pitcher_lineup, hud, banners, edit_mode, edit_plates, edit_font3,
                 profile, score_book, options, league_intro, league_setup, paper, title_logo, comics):
        out = part(orig)
        if isinstance(out, tuple):
            if len(out) == 3:
                out, r, b = out
                BLOBS.extend(b)
            else:
                out, r = out
            raw.update(r)
        for src, lst in out.items():
            fns.setdefault(src, []).extend(lst)

    def chain(lst):
        def run(b):
            for f in lst:
                f(b)
        return run
    return {src: chain(lst) for src, lst in fns.items()}, raw
