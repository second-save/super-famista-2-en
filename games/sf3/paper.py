"""SF3 post-game newspaper page labels (BG1, 64x64 cells scrolled with the d-pad).

BG1 tiles LZ $97:907D (block tile k = map tile k), defs LZ $9D:EF82, index lists $1E:E749 + $80*s (s = TL TR BL BR,
one per 32x32 screen; logged by tools/lua/metalog3.lua). Paper = colour 1 (tile 0), label ink 4. Each label: a page
rect whose cells start from their original pixels, the label colours inside `box` turned to bg, then the English.
Changed cells take tiles only label cells used (gfx.label_only_tiles; identical cells share one) through private
metatile copies (gfx.relabel). Player names on this page come from the team name blocks (build_sf3.team_blocks).
"""
import importlib.util
from pathlib import Path

from famlz import decompress
from gfxtext import _get, _put
from sf2mod import load

PAGE_TILES, PAGE_DEFS = 0x0B907D, 0x0EEF82
PAGE_IDX = tuple(0x0F6749 + 0x80 * s for s in range(4))
_bdf = load("text")._bdf
namefont = load("paper").namefont
_spec = importlib.util.spec_from_file_location("sf1_paper", Path(__file__).parents[1] / "sf1" / "paper.py")
_sf1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_sf1)
TINY = _sf1.TINY   # SF1's 3x5 font, for one-cell column headers


def mask(text, font):
    """{(x, y)}, width, height."""
    px, x = set(), 0
    for ch in text:
        if font == "big":   # Spleen 8x16, one cell per letter
            rows = [format(v, "08b").replace("0", ".").replace("1", "#") for v in _bdf()[ord(ch)]]
            w = 8
        elif font == "tiny":
            rows = TINY[ch].split() if ch != " " else ["..."]
            w = len(rows[0]) + 1
        else:
            rows = namefont.GLYPHS[ch]
            w = len(rows[0]) + 1
        px |= {(x + dx, y) for y, r in enumerate(rows) for dx, p in enumerate(r) if p == "#"}
        x += w
    h = max(y for _, y in px) + 1
    return px, x - (0 if font == "big" else 1), (16 if font == "big" else h)


class L:
    """rect (R0, R1, C0, C1) page cells; pieces [(text, centre col)] (a col n.5 centres on a cell boundary; None =
    centred in the rect); box = (x0, y0, x1, y1) rect pixels where erase colours -> bg (default the whole rect)."""
    def __init__(self, rect, pieces, font="big", erase=(4,), bg=1, fill=4, shadow=None, box=None, rot=False, dy=0):
        if isinstance(pieces, str):
            pieces = [(pieces, None)]
        self.rect, self.pieces, self.font, self.erase, self.bg = rect, pieces, font, erase, bg
        self.fill, self.shadow, self.box, self.rot, self.dy = fill, shadow, box, rot, dy

    def cells(self):
        R0, R1, C0, C1 = self.rect
        return [(R, C) for R in range(R0, R1 + 1) for C in range(C0, C1 + 1)]


LABELS = [
    L((3, 4, 3, 9), "BALL KID 2", "small", erase=(1,), bg=3, fill=1, box=(2, 3, 53, 13)),   # 野球くん2 (comic title)
    L((4, 5, 12, 15), "WIN"), L((7, 8, 12, 15), "LOSS"), L((10, 11, 12, 15), "SAVE"),         # 勝投手 敗投手 セーブ
    L((13, 14, 12, 17), "SCORES", erase=(4, 9)),          # 他球場の結果 (other games), over the box's top line
    L((3, 4, 24, 29), "HOMERS", "small", erase=(6, 8), bg=7, fill=8, shadow=6, box=(8, 2, 47, 13)),   # ホームラン
    L((23, 23, 24, 24), "m", "small"),                    # 分 (game length: "8m")
    L((23, 23, 31, 33), "FANS", "small"),                 # 人* (attendance)
    L((24, 24, 54, 57), "XX/XX", "small"),                # ○月×日 (any date)
    L((25, 25, 53, 57), "LUCKY", "small"),                # 大安吉日 (lucky day)
    L((29, 30, 6, 9), "BYE!"),                            # また明日 (see you tomorrow)
    L((1, 17, 58, 59), "NAMCOT SPORTS", erase=(2, 4), bg=3, fill=2, shadow=4, rot=True),   # ナムコットスポーツ banner
    # box score column headers (vertical kanji pairs -> tiny letters)
    L((23, 24, 35, 49), [("AB", 35), ("H", 38), ("AVG", 42.5), ("HR", 46.5), ("SO", 49)], "tiny"),
    L((32, 33, 11, 19), [("AB", 11), ("H", 13), ("HR", 15.5), ("RBI", 17), ("SB", 19)], "tiny"),
    L((32, 33, 30, 39), [("IP", 30), ("H", 33), ("HR", 35.5), ("SO", 37), ("R", 39)], "tiny"),
    L((32, 33, 51, 59), [("AB", 51), ("H", 53), ("HR", 55.5), ("RBI", 57), ("SB", 59)], "tiny"),
    L((48, 49, 30, 39), [("IP", 30), ("H", 33), ("HR", 35.5), ("SO", 37), ("R", 39)], "tiny"),
    L((62, 62, 26, 36), "PLAY FAIR NEXT TIME!", "small"),   # 次回も正々堂々と!! (bottom border)
]


def render(lab):
    """{(x, y) rect pixels: colour}."""
    R0, R1, C0, C1 = lab.rect
    W, H = (C1 - C0 + 1) * 8, (R1 - R0 + 1) * 8
    img = {}
    for text, col in lab.pieces:
        px, w, h = mask(text, lab.font)
        if lab.rot:   # clockwise: reads top to bottom
            px, w, h = {(h - 1 - y, x) for x, y in px}, h, w
        x0 = (W - w) // 2 if col is None else round((col - C0) * 8 + 4 - w / 2)
        y0 = (H - h) // 2 + lab.dy
        for x, y in px:
            if lab.shadow is not None:
                img.setdefault((x + x0 + 1, y + y0 + 1), lab.shadow)
            img[x + x0, y + y0] = lab.fill
    assert all(0 <= x < W and 0 <= y < H for x, y in img), (lab.pieces, W, H)
    if lab.box:
        x0, y0, x1, y1 = lab.box
        assert all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in img), (lab.pieces, lab.box)
    return img


def paper(orig):
    from gfx import Meta, label_only_tiles, relabel
    blk = decompress(orig, PAGE_TILES)[0]
    defs = bytearray(decompress(orig, PAGE_DEFS)[0])
    meta = Meta(orig, PAGE_IDX, defs)

    def sc(R, C):
        return (R // 32) * 2 + C // 32, R % 32, C % 32

    cells = {sc(R, C) for lab in LABELS for R, C in lab.cells()}
    pool = {"blank": 0, "free": label_only_tiles(orig, defs, PAGE_IDX, cells), "seen": {}}
    new, raw = [], {}
    for lab in LABELS:
        img = render(lab)
        R0, _, C0, _ = lab.rect
        out = {}
        for R, C in lab.cells():
            e = meta.get(*sc(R, C))
            src, hf, vf = (e & 0x3FF) * 32, e >> 14 & 1, e >> 15
            cell = bytearray(32)
            for y in range(8):
                for x in range(8):
                    X, Y = (C - C0) * 8 + x, (R - R0) * 8 + y
                    v = _get(blk, src, 7 - x if hf else x, 7 - y if vf else y)
                    bx = lab.box or (0, 0, 1 << 16, 1 << 16)
                    if v in lab.erase and bx[0] <= X <= bx[2] and bx[1] <= Y <= bx[3]:
                        v = lab.bg
                    _put(cell, 0, x, y, img.get((X, Y), v))
            out[R, C] = cell
        for (R, C), cell in out.items():
            s, r, c = sc(R, C)
            o, b = meta.own(s, r, c)
            raw[o] = b
            at = meta._at(s, r, c)   # clear the flips: the cell image is already upright
            meta.defs[at:at + 2] = (meta.get(s, r, c) & 0x3C00).to_bytes(2, "little")
            relabel(meta, new, s, {(r, c): None if cell == bytes(blk[:32]) else bytes(cell)}, pool, raw)

    def tiles(b):
        for t, img in new:
            b[t * 32:t * 32 + 32] = img

    def defs_fn(b):
        b[:] = meta.defs
    return {PAGE_TILES: [tiles], PAGE_DEFS: [defs_fn]}, raw
