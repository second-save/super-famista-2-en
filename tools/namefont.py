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
    "'": "# #", "-": ".. .. .. ##", "/": "..# ..# .#. .#. #.. #..", ".": ". . . . . #", " ": ". .", ",": ". . . . . # #", "!": "# # # # . #",
    "1": ".#. ##. .#. .#. .#. ###", "2": "##. ..# ..# .#. #.. ###", "3": "##. ..# .#. ..# ..# ##.",
    "0": ".#. #.# #.# #.# #.# .#.", "4": "#.# #.# #.# ### ..# ..#",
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


def lines16(name):
    """SF2 40x16 slot: one centred line, or two (split at the last space) when one would need squeezed gaps."""
    if sum(len(GLYPHS[c][0]) for c in name) + len(name) - 1 <= SLOT or " " not in name:
        return [name]
    head, _, tail = name.rpartition(" ")
    return [head, tail]


def render16(name, outline=False):
    """SF2 name image: 160 bytes = 5 top tiles then 5 bottom tiles, 2bpp colour 1, text centred in 40x16.
    outline: SF4 style, colour 3 on the 4 neighbours of each glyph pixel."""
    ls = lines16(name)
    tops = [4] if len(ls) == 1 else [0, 8]
    px = [[0] * SLOT for _ in range(16)]
    for line, top in zip(ls, tops):
        x0 = (SLOT - width(line)) // 2
        strip = render(line, max(x0, 0))
        for t in range(5):
            for y in range(7):
                b = strip[t * 16 + y * 2]
                for c in range(8):
                    if b >> (7 - c) & 1:
                        px[top + y][t * 8 + c] = 1
    if outline:
        for y, x in [(y, x) for y in range(16) for x in range(SLOT) if px[y][x] == 1]:
            for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
                if 0 <= ny < 16 and 0 <= nx < SLOT and not px[ny][nx]:
                    px[ny][nx] = 3
    out = bytearray()
    for half in (0, 8):
        for t in range(5):
            for y in range(8):
                row = [px[half + y][t * 8 + c] for c in range(8)]
                out += bytes((sum((v & 1) << (7 - c) for c, v in enumerate(row)),
                              sum((v >> 1) << (7 - c) for c, v in enumerate(row))))
    return bytes(out)


def fits16(name):
    return all(width(line) <= SLOT for line in lines16(name))


if __name__ == "__main__":
    if sys.argv[1:2] == ["--16"]:  # SF2: two lines allowed
        rows = [l.rstrip("\n").split("\t") for l in open(sys.argv[2], encoding="utf-8") if not l.startswith("#")]
        bad = [r[:3] for r in rows if not fits16(r[2])]
        for b in bad:
            print("\t".join(b), [width(x) for x in lines16(b[2])])
        print(f"{len(bad)} names over the 40x16 slot")
        sys.exit(1 if bad else 0)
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
