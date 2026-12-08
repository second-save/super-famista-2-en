"""In-game umpire banners (SF1, SF2): BG3 2bpp tile block at BG3 tile $100 plus tables of 3x12 map words (72 bytes
per banner). Redrawn from scratch into the given tile slots: colour 1 fill, 2 the lower edge of each stroke,
3 outline; letters are Spleen bold stretched to 20 px tall. Entries keep their palette.
banners = [(table offset, index, text)], slots = block tile numbers the banners may use.
"""
from functools import cache

import gfxtext


def _img(text, xs, bold=True, gap=2):
    m = gfxtext.text_mask(text, bold=bold, gap=gap)  # 2 px: outlines of neighbouring letters stay apart
    h, w = 20, int(len(m[0]) * xs)
    ink = {(x + 1, y + 2) for y in range(h) for x in range(w) if m[y * len(m) // h][int(x / xs)] == "#"}
    img = {}
    for x, y in ink:
        for a in (-1, 0, 1):
            for c in (-1, 0, 1):
                img[x + a, y + c] = 3
    for x, y in ink:
        img[x, y] = 1 if (x, y + 1) in ink and (x, y + 2) in ink else 2
    return img, w + 2


def _cols(text, xs):
    """(image, cols) at the widest stretch <= xs that fits 12 columns (thin letters as a last resort)."""
    for bold, gap in ((True, 2), (True, 1), (False, 2), (False, 1)):
        s = xs
        while s >= 1.0:
            img, w = _img(text, s, bold, gap)
            if w <= 96:
                return img, (w + 7) // 8
            s -= 0.05
    raise AssertionError(f"banner {text!r} wider than 12 tiles")


@cache
def layout(banners, nslots):
    """(tiles: [16 bytes], [(table offset, index, 36 slot indices or None)]): the widest common stretch whose
    distinct non-blank tiles fit nslots."""
    for xs in (1.5, 1.4, 1.3, 1.25, 1.2, 1.15, 1.1, 1.05, 1.0):
        tiles, index, maps = [], {}, []
        for off, idx, text in banners:
            img, cols = _cols(text, xs)
            x0 = (cols * 8 - max(x for x, _ in img) - 1) // 2
            pad = (12 - cols) // 2
            words = [None] * 36
            for row in range(3):
                for col in range(cols):
                    data = bytearray(16)
                    for y in range(8):
                        for x in range(8):
                            v = img.get((col * 8 + x - x0, row * 8 + y), 0)
                            data[y * 2] |= (v & 1) << (7 - x)
                            data[y * 2 + 1] |= (v >> 1) << (7 - x)
                    if any(data):
                        if bytes(data) not in index:
                            index[bytes(data)] = len(tiles)
                            tiles.append(bytes(data))
                        words[row * 12 + pad + col] = index[bytes(data)]
            maps.append((off, idx, words))
        if len(tiles) <= nslots:
            return tiles, maps
    raise AssertionError("banners do not fit")


def tile_edit(banners, slots):
    def fn(b):
        for t in slots:
            b[t * 16:t * 16 + 16] = bytes(16)
        for i, data in enumerate(layout(tuple(banners), len(slots))[0]):
            b[slots[i] * 16:slots[i] * 16 + 16] = data
    return fn


def tables(rom, banners, slots):
    """ROM edits [(offset, bytes)] for the banner table entries (original rom, for each entry's palette bits)."""
    out = []
    for off, idx, words in layout(tuple(banners), len(slots))[1]:
        base = off + idx * 72
        attr = next(rom[base + i * 2] | rom[base + i * 2 + 1] << 8 for i in range(36)
                    if rom[base + i * 2] | rom[base + i * 2 + 1]) & 0xFC00
        out.append((base, b"".join((0 if w is None else attr | 0x100 | slots[w]).to_bytes(2, "little")
                                   for w in words)))
    return out
