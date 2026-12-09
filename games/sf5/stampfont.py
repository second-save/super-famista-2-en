"""SF5 editor NAME DRAW: the hiragana / katakana stamp fonts (BG3 2bpp LZ, 81 glyphs 8x16, glyph i = tile
(i % 16) + 32 * (i // 16), bottom +16, ink colour 1 only) redrawn Latin. ◀▶ step through the glyphs in order, so
each mode starts with its own case: ひらがな = upper case first, カタカナ = lower case first. The name is kept as the
drawn picture, so no text encoding changes."""
import gfxtext

FONTS = {0x188000: "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,'-&!?:/()+#$%;<>*",
         0x18C52A: "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,'-&!?:/()+#$%;<>*"}
GLYPHS = 81
assert all(len(s) == GLYPHS for s in FONTS.values())


def draw(b, text):
    m = gfxtext.bdf()
    for i, ch in enumerate(text):
        rows = m[ch]
        x0 = (8 - len(rows[0])) // 2
        for half in (0, 1):
            off = ((i % 16) + 32 * (i // 16) + 16 * half) * 16
            for y in range(8):
                r = rows[8 * half + y]
                b[off + 2 * y] = sum(1 << (7 - x0 - x) for x, c in enumerate(r) if c == "#")
                b[off + 2 * y + 1] = 0


def edits(orig):
    return {src: [lambda b, s=s: draw(b, s)] for src, s in FONTS.items()}
