"""SF5 post-game newspaper headline sprites (docs/re/sf5.md "Newspaper").

Each headline is three sprite pictures, each drawn by a metasprite list in bank $8A (count, then 8-byte entries:
y, x, tile offset, size $AAAA = 32x32 else 16x16) over OBJ tiles that the game fills by DMA:
- top word ($F008, 16 entries): block table $89:D814, DMA lists $8A:D083 + [$8A:D12D + 2k] (src, VRAM word, size),
  metasprite [$8A:D14D + 2k], OBJ tiles $60-$BF. Entries 2/3 and 12-14 share their suffix chunk (ラン, タコ) and
  3/12 the number "3", 0/1 the big V: shared chunks are kept, only each entry's own chunks are redrawn.
- bottom word + side phrase ($F096 & 7): block table $89:D757 (block k>>1, page k&1 of 0x1000), metasprite
  [$8A:D03D + 2k], OBJ tiles $100-$17F.
- cheer phrase: LZ 0x25E8E7, 3 pages of 0x400 (決めた! ズバリ! 監督), metasprite $8A:8876 (slanted), tiles $E0-$FF.
Redraw: the part's box is erased (own tiles only), English is drawn in Spleen scaled (fill, inner and outer outline
colours read from the Japanese pixels of that part).
"""
from collections import Counter

import gfxtext
from famlz import decompress
from gfx import UMP_CALLS, paint, picture as bg_picture, small_mask, tall_mask

S16 = lambda v: v - 0x10000 if v & 0x8000 else v


def _w(rom, o):
    return rom[o] | rom[o + 1] << 8


def _file(bank, addr):
    return ((bank & 0x7F) << 15) + addr - 0x8000


def metasprite(rom, a, bank=0x8A):
    o = _file(bank, a)
    return [(S16(_w(rom, o + 2 + 8 * i)), S16(_w(rom, o + 4 + 8 * i)), _w(rom, o + 6 + 8 * i),
             32 if _w(rom, o + 8 + 8 * i) else 16) for i in range(_w(rom, o))]


def top(rom, k):
    """(block LZ offset, {OBJ tile: block offset}, metasprite) of top word k."""
    b = rom[0x4D814 + 3 * k:0x4D817 + 3 * k]
    tiles, o = {}, 0x55083 + _w(rom, 0x5512D + 2 * k)
    while _w(rom, o) != 0xFFFF:
        src, dst, n = _w(rom, o), _w(rom, o + 2), _w(rom, o + 4)
        tiles.update({(dst - 0x6000) // 16 + i: src + 32 * i for i in range(n // 32)})
        o += 6
    return _file(b[2], b[0] | b[1] << 8), tiles, metasprite(rom, _w(rom, 0x5514D + 2 * k)), 0x60


def bottom(rom, k):
    b = rom[0x4D757 + 3 * (k >> 1):0x4D75A + 3 * (k >> 1)]
    return (_file(b[2], b[0] | b[1] << 8), {0x100 + i: (k & 1) * 0x1000 + 32 * i for i in range(128)},
            metasprite(rom, _w(rom, 0x5503D + 2 * k)), 0x100)


def phrase(rom, k):
    return 0x25E8E7, {0xE0 + i: k * 0x400 + 32 * i for i in range(32)}, metasprite(rom, 0x8876), 0xE0


def picture(tiles, es, base):
    """{(x, y): [(block offset, tx, ty), ...]} of the sprite picture (top-left at 0, 0): every sprite covering the
    pixel, the shown one first (OAM order: first wins; the ones below show through its transparent pixels)."""
    x0, y0 = min(e[1] for e in es), min(e[0] for e in es)
    where = {}
    for y, x, t, sz in es:
        for yy in range(sz):
            for xx in range(sz):
                tile = base + t + xx // 8 + 16 * (yy // 8)
                if tile in tiles:
                    where.setdefault((x - x0 + xx, y - y0 + yy), []).append((tiles[tile], xx % 8, yy % 8))
    return where


def text_mask(lines, sx, sy, gap=2, bold=False):
    """Proportional Spleen lines, letters 2 px apart (space 3 px), scaled sx x sy; rows trimmed to the inked band (one band for
    all lines so they share a baseline). bold: 2 px vertical strokes (letters then 1 px apart). Returns rows of
    '#'/'.', lines max(2*sy, 3) px apart (4 when bold)."""
    f = gfxtext.bdf()
    raw = []
    for line in lines:
        rows = [""] * 16
        for i, ch in enumerate(line):
            g = f[ch] if ch != " " else ["..."] * 16
            cols = [x for x in range(len(g[0])) if any(r[x] == "#" for r in g)] or [0, len(g[0]) - 1]
            for y in range(16):   # proportional: glyph trimmed to its inked columns
                rows[y] += ("." * gap if i else "") + g[y][cols[0]:cols[-1] + 1]
        if bold:
            rows = ["".join("#" if "#" in r[max(x - 1, 0):x + 1] else "." for x in range(len(r) + 1)) for r in rows]
        raw.append(rows)
    ink = [y for rows in raw for y in range(16) if "#" in rows[y]]
    top_, bot = min(ink), max(ink)
    out, width = [], max(len(r[0]) for r in raw)
    for n, rows in enumerate(raw):
        if n:
            out += ["." * width * sx] * (4 if bold else max(2 * sy, 3))
        for y in range(top_, bot + 1):
            r = rows[y].center(width, ".")
            out += ["".join(c * sx for c in r)] * sy
    return out


def roles(colours):
    """(fill, inner, outer) from a part's Japanese pixels {(x, y): colour}."""
    edge = Counter(c for (x, y), c in colours.items() if c and any(not colours.get((x + dx, y + dy))
                                                                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))))
    outer = edge.most_common(1)[0][0]
    inner = Counter(c for (x, y), c in colours.items() if c and c != outer and any(
        colours.get((x + dx, y + dy)) == outer for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))).most_common(1)[0][0]
    fill = Counter(c for c in colours.values() if c not in (0, outer, inner)).most_common(1)
    return (fill[0][0], inner, outer) if fill else (inner, outer, outer)   # two-colour art: 2 px outline


def cells_of(where, box, own):
    x0, y0, x1, y1 = box
    return {p: v for p, v in where.items() if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 and v[0][0] in own}


def colours(b, cells):
    gfxtext.BPP = 4
    return {p: gfxtext._get(b, *v[0]) for p, v in cells.items()}


def draw(b, where, box, lines, sx, sy, own, erase, rgb, bold=False):
    """Erase the erase box (default: box; only pixels in own tiles), draw lines centred in box. own: set of block
    offsets of tiles that belong to this picture alone; rgb: (fill, inner, outer) read before any part was erased."""
    gfxtext.BPP = 4
    x0, y0, x1, y1 = box
    cells = cells_of(where, erase or box, own)
    fill, inner, outer = rgb
    m = text_mask(lines, sx, sy, bold=bold)
    while sx > 1 and len(m[0]) + 4 > x1 - x0 + 1:   # too wide: narrower scale
        sx -= 1
        m = text_mask(lines, sx, sy, bold=bold)
    mx = x0 + (x1 - x0 + 1 - len(m[0])) // 2
    my = y0 + (y1 - y0 + 1 - len(m)) // 2
    ink = {(mx + x, my + y) for y, r in enumerate(m) for x, c in enumerate(r) if c == "#"}
    ring = lambda s: {(x + dx, y + dy) for x, y in s for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - s
    r1 = ring(ink)
    r2 = ring(ink | r1)
    assert all(p in cells and x0 <= p[0] <= x1 and y0 <= p[1] <= y1 for p in ink | r1 | r2), \
        f"{lines} leaves its box {box}: {sorted(p for p in ink | r1 | r2 if p not in cells)[:3]}"
    for p, layers in cells.items():
        gfxtext._put(b, *layers[0], fill if p in ink else inner if p in r1 else outer if p in r2 else 0)
        for under in layers[1:]:   # hidden pixels would show through the new transparent ones
            if under[0] in own:
                gfxtext._put(b, *under, 0)


# (kind, index, [(box x0, y0, x1, y1), lines, sx, sy, own OBJ tiles (lo, hi) or None = all])
TOP = [(0, [((64, 0, 95, 63), ["H", "I", "T"], 2, 1, (0xA0, 0xC0))]),           # V打 (V kept)
       (1, [((80, 8, 111, 39), ["HR"], 1, 2, (0xA0, 0xC0), (48, 0, 111, 63))]), # Vアーチ
       (2, [((32, 0, 95, 63), ["RUN", "HR"], 2, 2, (0x80, 0xC0))]),               # 2ラン / 3ラン (shared suffix)
       (4, [((0, 0, 95, 63), ["GRAND", "SLAM"], 2, 2, None)]),                    # 満塁弾
       (5, [((0, 0, 95, 63), ["ACE", "SHINES"], 2, 2, None)]),                    # エースだ
       (6, [((0, 0, 95, 63), ["CLOSER", "HOLDS"], 2, 2, None)]),                  # 守護神
       (7, [((0, 0, 95, 63), ["HERO", "OF DAY"], 2, 2, None)]),                   # 快男児
       (8, [((0, 0, 95, 63), ["SMART", "MOVES"], 2, 2, None)]),                   # 采配
       (10, [((0, 0, 95, 63), ["BIG", "MISCUE"], 2, 2, None)]),                   # 誤算
       (11, [((0, 0, 95, 63), ["SO", "CLOSE"], 2, 2, None)]),                     # 無念
       (12, [((32, 0, 95, 63), ["AB", "NO HIT"], 1, 2, (0x80, 0xC0))]),          # 3/4/5タコ (shared suffix)
       (15, [((0, 0, 63, 39), ["OH"], 2, 2, None, (0, 0, 103, 71)),              # がっくり (staircase sprites)
             ((40, 40, 103, 71), ["NO!"], 2, 2, None)])]
MAIN = (0, 0, 63, 95)   # 快勝 / 逆転 / 惜敗: the kanji run under the side column (drawn after, so it wins)
BOTTOM = [(0, [((0, 0, 63, 95), ["TITLE", "WON"], 2, 2, None)]),                  # 優勝
          (1, [((0, 16, 51, 95), ["EASY", "WIN"], 2, 2, None, MAIN), ((52, 0, 83, 63), list("NICE"), 2, 1, None)]),
          (2, [((0, 16, 51, 95), ["COME", "BACK"], 2, 2, None, MAIN), ((52, 0, 83, 63), list("WOW!"), 2, 1, None)]),
          (3, [((0, 0, 111, 79), ["WALK", "OFF"], 2, 2, None)]),                  # サヨナラ
          (4, [((0, 16, 51, 95), ["CLOSE", "LOSS"], 1, 2, None, MAIN), ((52, 0, 83, 63), list("ALAS"), 2, 1, None)]),
          (5, [((0, 0, 111, 79), ["ROUTED"], 2, 3, None)]),                        # ボロ負け
          (6, [((0, 0, 63, 95), ["JAPAN", "NO. 1"], 2, 2, None)])]                 # 日本一
PH = (0, 0, 63, 39)   # slanted sprite rows: only y 8-31 is a full 64 px wide
PHRASES = [(0, [((0, 8, 63, 31), ["BANG!"], 1, 2, None, PH)]),                     # 決めた!
           (1, [((0, 8, 63, 31), ["BINGO!"], 1, 2, None, PH)]),                    # ズバリ!
           (2, [((0, 8, 63, 31), ["BOSS"], 1, 2, None, PH)])]                      # 監督


# Newspaper + box score BG2 (one 64x64 map, 4x4-tile metatile defs LZ $CC:8000 = 0x260000, tiles LZ $C5:E70C =
# 0x22E70C: 235 tiles, the loader at $8A:CCB0 DMAs a fixed 0x2000 bytes, so tiles $EB-$FF are free to append).
BG_TILES, BG_DEFS = 0x22E70C, 0x260000
# Cells that need a tile of their own: (map word, a tile the same metatile also holds or None) -> new tile in order.
# Mirrored halves of the masthead (ー, ツ), the pitcher header's 点 (batter's is RBI), 回's v-flipped bottom, 率 of
# 防御率 (shared with 通算率), and the blank cell right of 分 / 人 (MIN / ATT need 16 px).
NEW = [(0x4827, None), (0x4834, None), (0x4837, None),
       (0x08D6, 0xAF), (0x08D7, 0xAF), (0x08DC, 0xB1), (0x08DD, 0xB1),
       (0x88E3, None), (0x88E4, None), (0x08DB, 0xE7), (0x08E1, 0xEA),
       (0x0807, 0x4E), (0x0807, 0x4F)]
N = {k: 0xEB + i for i, k in enumerate(NEW)}
MAST = [[0x09, 0x0A], [0x13, 0x14], [0x1D, 0x1E], [0x23, 0x24], [0x25, 0x26], [0x27, N[NEW[0]]], [0x2A, 0x2B],
        [0x30, 0x31], [0x34, N[NEW[1]]], [0x37, N[NEW[2]]], [0x3A, 0x3B], [0x3D, 0x3E], [0x40, 0x41]]
# (rect of tiles, text, font); header cells are 16x16, the AVG/ERA plates 32x16 (white on dark, corners kept).
BG_LABELS = [
    ([[0x4E, N[NEW[11]]]], "MIN", "small"), ([[0x4F, N[NEW[12]]]], "ATT", "small"),   # 分 人 (game time, attendance)
    ([[0x83, 0x84], [0x85, 0x86]], "AB", "tall"), ([[0x87, 0x88], [0x89, 0x8A]], "H", "tall"),   # 打 安
    ([[0xAA, 0xAB], [0xAC, 0xAD]], "HR", "tall"), ([[0xD6, 0xD7], [0xDC, 0xDD]], "RBI", "tall"),   # 本 点
    ([[0xBA, 0xBB], [0xBC, 0xBD]], "SB", "tall"),                                                   # 盗
    ([[0xD8, 0xD9, 0xDA, 0xDB], [0xDE, 0xDF, 0xE0, 0xE1]], "AVG", "tall"),                         # 通算率
    ([[0xE3, 0xE4], [N[NEW[7]], N[NEW[8]]]], "IP", "tall"),                                         # 回
    ([[0xAE, 0xAF], [0xB0, 0xB1]], "K", "tall"),                                                 # 振
    ([[N[NEW[3]], N[NEW[4]]], [N[NEW[5]], N[NEW[6]]]], "R", "tall"),                               # 点 (pitcher)
    ([[0xE5, 0xE6, 0xE7, N[NEW[9]]], [0xE8, 0xE9, 0xEA, N[NEW[10]]]], "ERA", "tall")]             # 防御率
# Box-score font (BG3 2bpp LZ $CC:E62A = 0x26662A, 16x16 glyph c = tiles c, c+1 / c+16, c+17).
POS_FONT = 0x26662A
POS_GLYPHS = {0x60: "W", 0x62: "L", 0x66: "P", 0x68: "C", 0x6A: "1B", 0x6C: "2B", 0x6E: "3B", 0x80: "SS",
              0x82: "LF", 0x84: "CF", 0x86: "RF", 0x88: "DH", 0xA2: "PH", 0xA4: "PR"}   # 勝敗 投捕一二三遊左中右指 打走


def _flip(tile, word):
    """4bpp tile bytes as the map word shows it (h/v flip baked in)."""
    t = bytearray(tile)
    if word & 0x4000:
        t = bytearray(int(f"{v:08b}"[::-1], 2) for v in t)
    if word & 0x8000:
        t = bytearray(b"".join(bytes(t[h + 2 * (7 - y):h + 2 * (7 - y) + 2]) for h in (0, 16) for y in range(8)))
    return bytes(t)


def bg_defs(orig):
    """{def word offset: new tile} for NEW, each cell found once."""
    d = decompress(orig, BG_DEFS)[0]
    w = [d[i] | d[i + 1] << 8 for i in range(0, len(d), 2)]
    out = {}
    for word, near in NEW:
        if word == 0x0807:   # the blank right of 分 / 人
            hits = [i + 1 for i, v in enumerate(w) if v & 0x3FF == near and w[i + 1] == word and i % 4 != 3]
        else:
            hits = [i for i, v in enumerate(w) if v == word and (near is None or any(
                x & 0x3FF == near for x in w[i // 16 * 16:i // 16 * 16 + 16]))]
        assert len(hits) == 1, (hex(word), hits)
        out[hits[0]] = N[(word, near)]
    return out


def _bg_mask(text, font):
    return small_mask(text) if font == "small" else tall_mask(text, bold=text != "RBI")   # bold RBI fills its 16 px


def bg_edits(orig):
    """{LZ src: [fn]} for the BG2 tiles and defs and the box-score font."""
    defs = bg_defs(orig)
    d = decompress(orig, BG_DEFS)[0]
    old = {k: d[2 * k] | d[2 * k + 1] << 8 for k in defs}

    def tiles(b):
        assert len(b) == 0xEB * 32
        for k, t in sorted(defs.items(), key=lambda kv: kv[1]):
            b += _flip(b[(old[k] & 0x3FF) * 32:(old[k] & 0x3FF) * 32 + 32], old[k])
        assert len(b) <= 0x2000
        # masthead: NAMCO SPORTS rotated clockwise (reads top to bottom), red on cream
        where, img = bg_picture(b, MAST)
        bg, ink = [c for c, _ in Counter(sum(img, [])).most_common(2)]
        m = text_mask(["NAMCO SPORTS"], 1, 1, gap=1)
        rot = ["".join(m[len(m) - 1 - y][x] for y in range(len(m))) for x in range(len(m[0]))]
        assert len(rot) <= len(img) and len(rot[0]) <= 16
        paint(b, MAST, rot, ink, bg, bg, y0=(len(img) - len(rot)) // 2,
              keep=lambda x, y: img[y][x] not in (bg, ink))   # the dot pattern under ツ
        for rect, text, font in BG_LABELS:
            where, img = bg_picture(b, rect)
            bg, ink = [c for c, _ in Counter(sum(img, [])).most_common(2)]   # plates: dark fill, white kanji
            m = _bg_mask(text, font)
            assert len(m[0]) <= len(img[0]), text
            keep = (lambda x, y, img=img, bg=bg, ink=ink: img[y][x] not in (bg, ink))
            paint(b, rect, m, ink, bg, bg, y0=(len(img) - len(m)) // 2, keep=keep)

    def words(b):
        for k, t in defs.items():
            b[2 * k:2 * k + 2] = ((old[k] & 0x3C00) | t).to_bytes(2, "little")

    def font(b):
        for c, text in POS_GLYPHS.items():
            rect = [[c, c + 1], [c + 16, c + 17]]
            where, img = bg_picture(b, rect, bpp=2)
            bg, ink = [c for c, _ in Counter(sum(img, [])).most_common(2)]
            m = text_mask([text], 1, 1, gap=1)
            assert len(m[0]) <= 15, text
            keep = (lambda x, y, img=img, bg=bg, ink=ink: img[y][x] not in (bg, ink))
            paint(b, rect, m, ink, bg, bg, y0=(16 - len(m)) // 2, keep=keep, bpp=2)
    return {BG_TILES: [tiles], BG_DEFS: [words], POS_FONT: [font]}


# At-bat result plates in the umpire-call sheet (gfx.UMP_CALLS, BG3 2bpp): plate k = 32x16, top tiles $80 + 16(k // 2)
# + 8(k % 2) (4 wide), bottom the 4 tiles right of it; inside x 3-28, y 3-12 fill 1, ink 3 (frame 2/3 kept).
RESULTS = ["OUT", "K", "HIT", "2B", "3B", "SOLO", "2-RUN", "3-RUN", "SLAM", "WALK", "HBP", "ERROR"]
# アウト 三振 ヒット 2塁打 3塁打 ソロホーマー 2ランホーマー 3ランホーマー 満塁ホーマー 四球 死球 エラー


def results(b):
    for k, text in enumerate(RESULTS):
        top = 0x80 + 16 * (k // 2) + 8 * (k % 2)
        rect = [list(range(top, top + 4)), list(range(top + 4, top + 8))]
        m = small_mask(text)
        assert len(m[0]) <= 26, text
        paint(b, rect, m, 3, 1, 1, x0=3 + (26 - len(m[0])) // 2, y0=3 + (10 - len(m)) // 2,
              keep=lambda x, y: not (3 <= x <= 28 and 3 <= y <= 12), bpp=2)


# Scoreboard-view banners (OBJ 4bpp LZ $A0:8000 = 0x100000, loaded at 7F:2000 by $87:B4AF): $02C2 picks a 0x800
# region (base below); its chunks are copied to the staging buffer 7F:1000 (= OBJ tile $80) and drawn by the 80x32
# metasprite $80:D5BA.
BANNER_SHEET = 0x100000
BANNER_LIST = 0xD5BA   # bank $80
BANNER_COPIES = [(0x900, 0x100, 0x000), (0xB00, 0x100, 0x200), (0xC00, 0x180, 0x300), (0xE00, 0x180, 0x500)]
BANNERS = [(0x0100, ["GAME SET"], 1, 2), (0x0900, ["EXTRA", "INNINGS"], 1, 1), (0x1100, ["LAST", "INNING"], 1, 1),
           (0x1900, ["LUCKY 7"], 1, 2)]   # ゲームセット 延長戦 最終回 ラッキー7


def banners(orig):
    es = metasprite(orig, BANNER_LIST, 0x80)
    out = []
    for base, lines, sx, sy in BANNERS:
        tiles = {}
        for st, n, src in BANNER_COPIES:
            tiles.update({0x80 + (st + i) // 32: base + src + i for i in range(0, n, 32)})
        where = picture(tiles, es, 0)
        own = set(tiles.values())
        box = (0, 0, max(x for x, y in where), max(y for x, y in where))
        out.append((where, box, lines, sx, sy, own))

    def fn(b):
        for where, box, lines, sx, sy, own in out:
            draw(b, where, box, lines, sx, sy, own, None, roles(colours(b, cells_of(where, box, own))), bold=True)
    return fn


def edits(orig):
    out = bg_edits(orig)
    out[UMP_CALLS] = [results]
    out[BANNER_SHEET] = [banners(orig)]
    for kind, table in ((top, TOP), (bottom, BOTTOM), (phrase, PHRASES)):
        for k, parts in table:
            src, tiles, es, base = kind(orig, k)
            where = picture(tiles, es, base)

            def fn(b, tiles=tiles, where=where, parts=parts):
                todo = []
                for box, lines, sx, sy, own, *erase in parts:
                    lo, hi = own or (0, 0x200)
                    own = {o for t, o in tiles.items() if lo <= t < hi}
                    todo.append((box, lines, sx, sy, own, (erase or [None])[0],
                                 roles(colours(b, cells_of(where, box, own)))))
                for args in todo:
                    draw(b, where, *args)
            out.setdefault(src, []).append(fn)
    return out
