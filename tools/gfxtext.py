"""Redraw text drawn as BG tiles: erase the Japanese glyph colours in a rectangle, draw outlined English.

Pure Python (the build runs without Pillow). A rectangle is given as its tilemap entries, captured once from a
VRAM dump with the CLI, so the build needs no dump:

    python3 tools/gfxtext.py rect VRAM.bin MAPWORD X Y W H        # prints the entries + colour histogram
    python3 tools/gfxtext.py preview BLOCK.bin TILEDELTA ENTRIES.. # (debug) ASCII view of the rect

redraw(block, delta, rows, text, fill, outline, glyph) edits `block` (decompressed 4bpp tiles) in place:
    delta    byte offset to subtract from tile*32 to get the block offset (tile 0 of the BG chr base = -delta)
    rows     tilemap entries, row-major (vhopppcc cccccccc)
    glyph    colour indices that belong to the Japanese text (erased: each pixel takes the nearest non-glyph
             pixel above or below in its column)
"""
import sys
from pathlib import Path

FONT = Path(__file__).parent / "fonts/spleen-8x16.bdf"
_font = None


def bdf():
    """{char: (rows of '#'/'.', width)} trimmed to the inked columns."""
    global _font
    if _font:
        return _font
    _font, cur, bits = {}, None, None
    for line in FONT.read_text().splitlines():
        if line.startswith("ENCODING"):
            cur = int(line.split()[1])
        elif line == "BITMAP":
            bits = []
        elif line == "ENDCHAR":
            rows = ["".join("#" if int(h, 16) >> (7 - i) & 1 else "." for i in range(8)) for h in bits]
            cols = [c for c in range(8) if any(r[c] == "#" for r in rows)]
            if cols:
                rows = [r[cols[0]:cols[-1] + 1] for r in rows]
            else:
                rows = ["...." for _ in rows]
            _font[chr(cur)] = rows
            bits = None
        elif bits is not None:
            bits.append(line.strip())
    return _font


def text_mask(text, bold=True, gap=1):
    """Text -> list of rows ('#'/'.'), 16 tall, letters gap px apart, emboldened 1 px to the right."""
    f = bdf()
    rows = [""] * 16
    for i, ch in enumerate(text):
        g = f[ch]
        if bold:
            g = ["".join("#" if r[x] == "#" or (x and r[x - 1] == "#") else "." for x in range(len(r))) + r[-1]
                 for r in g]
        for y in range(16):
            rows[y] += ("." * gap if i else "") + g[y]
    # trim blank rows top and bottom
    while rows and "#" not in rows[0]:
        rows.pop(0)
    while rows and "#" not in rows[-1]:
        rows.pop()
    return rows


BPP = 4  # SNES planar depth of the block being edited: set by the caller (4, or 8 for mode-3 BG1)


def _get(block, off, x, y):
    p = 0
    for plane in range(BPP):
        b = block[off + (plane // 2) * 16 + y * 2 + (plane & 1)]
        p |= (b >> (7 - x) & 1) << plane
    return p


def _put(block, off, x, y, v):
    for plane in range(BPP):
        i = off + (plane // 2) * 16 + y * 2 + (plane & 1)
        m = 1 << (7 - x)
        block[i] = (block[i] | m) if v >> plane & 1 else (block[i] & ~m & 0xFF)


def _pixels(rows):
    """Yield (px, py, tile, tx, ty) mapping rect pixels to tile pixels, honouring flips."""
    for ty, row in enumerate(rows):
        for tx, e in enumerate(row):
            tile, h, v = e & 0x3FF, e >> 14 & 1, e >> 15 & 1
            for y in range(8):
                for x in range(8):
                    yield tx * 8 + x, ty * 8 + y, tile, (7 - x if h else x), (7 - y if v else y)


def erase(block, delta, rows, glyph, bg, ymax=None, ymin=0):
    """Glyph-coloured pixels of the rect (rect pixel rows ymin..ymax-1) -> bg. Plain tiles are left alone.
    bg=None: take the nearest non-glyph pixel of the rect instead (text over a patterned background)."""
    glyph = set(glyph)
    if bg is None:
        assert not ymin
        px_at = {(px, py): (t * 8 * BPP - delta, x, y) for px, py, t, x, y in _pixels(rows)}
        val = {k: _get(block, *v) for k, v in px_at.items()}
        keep = {k: v for k, v in val.items() if v not in glyph}
        for (px, py), v in val.items():
            if v in glyph and (ymax is None or py < ymax):
                for d in range(1, 16):
                    near = [keep[px + a, py + b] for a in range(-d, d + 1) for b in (-d + abs(a), d - abs(a))
                            if (px + a, py + b) in keep]
                    if near:
                        _put(block, *px_at[px, py], max(set(near), key=near.count))
                        break
        return
    for px, py, t, x, y in _pixels(rows):
        off = t * 8 * BPP - delta
        if ymin <= py and (ymax is None or py < ymax) and _get(block, off, x, y) in glyph:
            _put(block, off, x, y, bg)


def draw(block, delta, rows, text, fill, outline, dy=0, dx=0, bold=True, shadow=False, align="center", gap=1,
         mask=None):
    """Outlined (or drop-shadowed) text in the rect; its tiles must be distinct (checked; the caller checks that
    no other cell of the screen uses them). mask: rows of '#'/'.' to draw instead of text (another font)."""
    w, h = len(rows[0]) * 8, len(rows) * 8
    tiles = [e & 0x3FF for r in rows for e in r]
    assert len(set(tiles)) == len(tiles), f"rect reuses a tile: {sorted(tiles)}"
    img = [[0] * w for _ in range(h)]
    where = {}
    for px, py, t, x, y in _pixels(rows):
        off = t * 8 * BPP - delta
        img[py][px] = _get(block, off, x, y)
        where[px, py] = (off, x, y)
    m = mask or text_mask(text, bold=bold, gap=gap)
    mw, mh = len(m[0]), len(m)
    assert mw + 2 <= w + (2 if shadow else 0) and mh + 1 <= h, f"{text!r} {mw}x{mh} does not fit {w}x{h}"
    x0 = {"center": (w - mw) // 2, "left": 1, "right": w - mw - 2}[align] + dx
    y0 = (h - mh) // 2 + dy
    ink = {(x0 + x, y0 + y) for y in range(mh) for x in range(mw) if m[y][x] == "#"}
    if shadow:
        ring = {(x + a, y + b) for x, y in ink for a, b in ((1, 0), (1, 1), (0, 1))} - ink
    else:
        ring = {(x + a, y + b) for x, y in ink for a in (-1, 0, 1) for b in (-1, 0, 1)} - ink
    for x, y in ring:
        if 0 <= x < w and 0 <= y < h:
            img[y][x] = outline
    for x, y in ink:
        img[y][x] = fill
    for (px, py), (off, x, y) in where.items():
        _put(block, off, x, y, img[py][px])


def rect(vram, mapword, x, y, w, h):
    """Tilemap entries of a 32x32 map (word address) rectangle."""
    out = []
    for yy in range(y, y + h):
        row = []
        for xx in range(x, x + w):
            a = (mapword + yy * 32 + xx) * 2
            row.append(vram[a] | vram[a + 1] << 8)
        out.append(row)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "rect":
        vram = Path(sys.argv[2]).read_bytes()
        mw, x, y, w, h = (int(a, 0) for a in sys.argv[3:8])
        r = rect(vram, mw, x, y, w, h)
        print("[" + ",\n ".join("[" + ", ".join(f"0x{e:04X}" for e in row) + "]" for row in r) + "]")
    elif sys.argv[1] == "preview":  # preview VRAM.bin MAPWORD X Y W H BLOCK DELTA: colour indices as hex digits
        vram = Path(sys.argv[2]).read_bytes()
        mw, x, y, w, h = (int(a, 0) for a in sys.argv[3:8])
        block, delta = Path(sys.argv[8]).read_bytes(), int(sys.argv[9], 0)
        BPP = int(sys.argv[10]) if len(sys.argv) > 10 else 4
        rows = rect(vram, mw, x, y, w, h)
        img = [[0] * (w * 8) for _ in range(h * 8)]
        for px, py, t, tx, ty in _pixels(rows):
            img[py][px] = _get(block, t * 8 * BPP - delta, tx, ty)
        print("\n".join("".join("%x" % v if v < 16 else chr(ord("g") + v - 16) if v < 36 else "@" for v in r)
                        for r in img))
    elif sys.argv[1] == "selftest":
        m = text_mask("League")
        print("\n".join(m))
