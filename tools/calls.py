"""Umpire calls PLAY BALL / CHANGE / GAME SET (SF1, SF2): 4bpp block of three 16x2-tile strips, tile n at n*32.
Gradient fill by row (15 at the top down to 10), outline 9, on 0."""
import gfxtext

TEXT = ["PLAY BALL", "CHANGE", "GAME SET"]
GRAD = [15, 14, 14, 14, 13, 13, 13, 12, 12, 12, 11, 11, 11, 10]


def edit(widths):
    """widths: the game shows only the sprites the Japanese word covered (ink x 0..W-1 per strip)."""
    def fn(b):
        for k, text in enumerate(TEXT):
            m = gfxtext.text_mask(text, bold=True, gap=2)
            h, xs = len(GRAD), 1.5
            while int(len(m[0]) * xs) + 2 > widths[k]:
                xs -= 0.05
            assert xs >= 1.0, text
            w = int(len(m[0]) * xs)
            x0 = (widths[k] - w) // 2
            ink = {(x0 + x, 1 + y) for y in range(h) for x in range(w) if m[y * len(m) // h][int(x / xs)] == "#"}
            img = {(x + a, y + c): 9 for x, y in ink for a in (-1, 0, 1) for c in (-1, 0, 1)}
            img.update({(x, y): GRAD[y - 1] for x, y in ink})
            for r in range(2):
                for c in range(16):
                    off = ((k * 2 + r) * 16 + c) * 32
                    for y in range(8):
                        for x in range(8):
                            gfxtext._put(b, off, x, y, img.get((c * 8 + x, r * 8 + y), 0))
    return fn
