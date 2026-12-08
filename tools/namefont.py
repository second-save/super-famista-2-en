"""Proportional name font (7 rows: caps rows 0-5, x-height rows 2-5, descender row 6) and the 5-tile renderer.

    render(name) -> 80 bytes: 5 SNES 2bpp tiles (colour 1), the name drawn left to right with 1 px gaps.
    width(name)  -> pixels used; the slot is 40 px (5 tiles).
    python3 -X utf8 tools/namefont.py games/sf1/names.tsv     # width report, exit 1 if any name is over 40 px
"""
import sys

SLOT = 40
# each glyph: rows top to bottom, '#' = pixel; rows shorter than 7 are padded at the bottom
_SRC = {
    "A": ".##. #..# #..# #### #..# #..#", "B": "###. #..# ###. #..# #..# ###.",
    "C": ".### #... #... #... #... .###", "D": "###. #..# #..# #..# #..# ###.",
    "E": "#### #... ###. #... #... ####", "F": "#### #... ###. #... #... #...",
    "G": ".### #... #.## #..# #..# .###", "H": "#.# #.# ### #.# #.# #.#",
    "I": "### .#. .#. .#. .#. ###", "J": "..## ...# ...# ...# #..# .##.",
    "K": "#.# #.# ##. #.# #.# #.#", "L": "#... #... #... #... #... ####",
    "M": "#...# ##.## #.#.# #...# #...# #...#", "N": "#..# ##.# #.## #..# #..# #..#",
    "O": ".##. #..# #..# #..# #..# .##.", "P": "###. #..# #..# ###. #... #...",
    "Q": ".##. #..# #..# #..# #.#. .#.#", "R": "###. #..# #..# ###. #.#. #..#",
    "S": ".### #... .##. ...# ...# ###.", "T": "### .#. .#. .#. .#. .#.",
    "U": "#..# #..# #..# #..# #..# .##.", "V": "#...# #...# #...# .#.#. .#.#. ..#..",
    "W": "#...# #...# #.#.# #.#.# ##.## #...#", "X": "#..# #..# .##. .##. #..# #..#",
    "Y": "#.# #.# #.# .#. .#. .#.", "Z": "#### ...# ..#. .#.. #... ####",
    "a": "... ... .## #.# #.# .##", "b": "#.. #.. ##. #.# #.# ##.",
    "c": ".. .. .# #. #. .#", "d": "..# ..# .## #.# #.# .##",
    "e": "... ... .#. ### #.. .##", "f": ".# #. ## #. #. #.",
    "g": "... ... .## #.# #.# .## ##.", "h": "#.. #.. ##. #.# #.# #.#",
    "i": "# . # # # #", "j": ".# .. .# .# .# .# #.",
    "k": "#.. #.. #.# ##. #.# #.#", "l": "# # # # # #",
    "m": "..... ..... ##.#. #.#.# #.#.# #.#.#", "n": "... ... ##. #.# #.# #.#",
    "o": "... ... .#. #.# #.# .#.", "p": "... ... ##. #.# #.# ##. #..",
    "q": "... ... .## #.# #.# .## ..#", "r": ".. .. #. ## #. #.",
    "s": ".. .. .# #. .# #.", "t": ".. #. ## #. #. .#",
    "u": "... ... #.# #.# #.# .##", "v": "... ... #.# #.# #.# .#.",
    "w": "..... ..... #...# #...# #.#.# .#.#.", "x": "... ... #.# .#. .#. #.#",
    "y": "... ... #.# #.# #.# .## ##.", "z": "... ... ### ..# #.. ###",
    "'": "# #", "-": ".. .. .. ##", ".": ". . . . . #", " ": ". .", ",": ". . . . . # #", "!": "# # # # . #",
    "1": ".#. ##. .#. .#. .#. ###", "2": "##. ..# ..# .#. #.. ###", "3": "##. ..# .#. ..# ..# ##.",
}
GLYPHS = {}
for ch, src in _SRC.items():
    rows = src.split()
    w = len(rows[0])
    assert all(len(r) == w for r in rows), ch
    GLYPHS[ch] = [r.ljust(w, ".") for r in rows] + ["." * w] * (7 - len(rows))


def _touch(a, b):
    """Would glyph b drawn right against glyph a (no gap) touch it, edge-on or diagonally?"""
    ga, gb = GLYPHS[a], GLYPHS[b]
    for y in range(7):
        if ga[y][-1] == "#" and any(gb[yy][0] == "#" for yy in (y - 1, y, y + 1) if 0 <= yy < 7):
            return True
    return False


def gaps(name):
    """1 px between letters; when the name is over the slot, drop gaps (right to left) where letters don't touch."""
    g = [1] * (len(name) - 1)
    over = sum(len(GLYPHS[c][0]) for c in name) + len(g) - SLOT
    for allow_touch in (False, True):  # non-touching pairs first; touching only as a last resort
        for i in reversed(range(len(g))):
            if over <= 0:
                return g
            if g[i] and " " not in name[i:i + 2] and (allow_touch or not _touch(name[i], name[i + 1])):
                g[i] = 0
                over -= 1
    return g


def width(name):
    return sum(len(GLYPHS[c][0]) for c in name) + sum(gaps(name))


def render(name, x0=0):
    px = [[0] * SLOT for _ in range(8)]
    x = x0
    gp = gaps(name) + [0]
    for c, gap in zip(name, gp):
        g = GLYPHS[c]
        for y, row in enumerate(g):
            for dx, p in enumerate(row):
                if p == "#" and x + dx < SLOT:
                    px[y][x + dx] = 1
        x += len(g[0]) + gap
    out = bytearray()
    for t in range(5):
        for y in range(8):
            lo = 0
            for c in range(8):
                lo |= px[y][t * 8 + c] << (7 - c)
            out += bytes((lo, 0))  # colour 1 = bitplane 0 only
    return bytes(out)


if __name__ == "__main__":
    bad = 0
    for line in open(sys.argv[1], encoding="utf-8"):
        if line.startswith("#"):
            continue
        idx, jp, en, *_ = line.rstrip("\n").split("\t")
        w = width(en)
        if w > SLOT:
            bad += 1
            print(f"{idx}\t{en}\t{w}px")
    print(f"{bad} names over {SLOT}px")
    sys.exit(1 if bad else 0)
