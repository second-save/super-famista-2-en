"""SF2 font text in English (docs/re/sf2.md "Font text"): ASCII 8x16 glyphs over the kana font, charmap byte = ASCII,
the 20 strings (games/sf2/strings.tsv) and the 100 personality-test records (games/sf2/questions.tsv).
Used by tools/build_sf2.py."""
from functools import cache
from pathlib import Path

HERE = Path(__file__).parent
FONT_BLOCK = 0x0ECB79          # LZ $1D:CB79 -> $7F:0000, font codes $00-$FE (code c at c*16, 2 tiles)
FONT_BLOCK2 = 0x0F835D         # LZ $1F:835D -> $7F:1000, font codes $100-$1FE
CHARMAP, STRINGS, QUESTIONS = 0x2FB40, 0x2FD40, 0x2BCC0
Q_LINES, Q_FIRST, Q_CELLS, A_CELLS = 3, 22, 23, 18
SPLEEN = HERE.parents[1] / "tools/fonts/spleen-8x16.bdf"


def code(ch):
    """ASCII char -> font code (glyph for 0x20 + k at code 2k: tiles $200 + 2k / +1)."""
    o = ord(ch)
    assert 0x20 <= o <= 0x7E, repr(ch)
    return 2 * (o - 0x20)


@cache
def _bdf():
    glyphs, cur, bits = {}, None, None
    for line in SPLEEN.read_text().splitlines():
        if line.startswith("ENCODING"):
            cur = int(line.split()[1])
        elif line == "BITMAP":
            bits = []
        elif line == "ENDCHAR":
            if 0x20 <= cur <= 0x7E:
                assert len(bits) == 16, cur
                glyphs[cur] = bytes(bits)
            bits = None
        elif bits is not None:
            bits.append(int(line, 16))
    return glyphs


# Letters with a mark, typed as letter + ´ / ¨ key (the old ゛ / ゜ keys): the hero password needs 162 symbols.
# Marked k: font code MARK_CODE + 2k (old kana glyphs, unused now), charmap byte MARK_BYTE + k.
LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"
MARKED = [(c, "´") for c in LETTERS] + [(c, "¨") for c in "AEIOUYHWaeiouyhw"]
MARK_CODE, MARK_BYTE = 0xBE, 0x80
MARKS = {"´": (0b00011000, 0b00110000), "¨": (0b01101100, 0b01101100)}


def mcode(c, mark):
    return MARK_CODE + 2 * MARKED.index((c, mark))


def glyph(c, mark=None):
    """16 rows; a mark sits 2 rows over the glyph's top with a 1-row gap (the glyph moves down if needed)."""
    rows = list(_bdf()[ord(c)])
    if mark is None:
        return rows
    if c in "ij":
        rows[:5] = [0] * 5  # the dot gives way to the mark
    top = next(y for y, r in enumerate(rows) if r)
    if top < 3:
        rows = [0] * (3 - top) + rows[:16 - (3 - top)]
        top = 3
    rows[top - 3], rows[top - 2] = MARKS[mark]
    return rows


def _put(block, first, fc, rows):
    at = (fc - first) * 16
    if 0 <= at and at + 32 <= len(block):
        block[at:at + 32] = bytes(b for r in rows for b in (r, 0))


def font(block, first=0):
    """Spleen 8x16 ASCII + the marked letters into one kana font block (colour 1 = bitplane 0): FONT_BLOCK holds
    codes from 0, FONT_BLOCK2 from $100."""
    assert len(block) == 0x1000
    for o in _bdf():
        _put(block, first, code(chr(o)), glyph(chr(o)))
    for c, mark in MARKED:
        _put(block, first, mcode(c, mark), glyph(c, mark))
    assert mcode(*MARKED[-1]) < 0x1C8  # digits $1C8+ stay (profile numbers)


def charmap():
    """256 words: byte b in 0x20-0x7E -> its glyph's code, MARK_BYTE + k -> marked k, anything else -> blank."""
    out = bytearray(512)
    for b in range(0x20, 0x7F):
        out[2 * b:2 * b + 2] = code(chr(b)).to_bytes(2, "little")
    for k, (c, mark) in enumerate(MARKED):
        out[2 * (MARK_BYTE + k):2 * (MARK_BYTE + k) + 2] = mcode(c, mark).to_bytes(2, "little")
    return bytes(out)


def _rows(path, n):
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        cols = line.split("\t")
        assert len(cols) == n, line
        rows.append(cols)
    return rows


def wrap(text, widths):
    lines, cur, i = [], "", 0
    for word in text.split(" "):
        if not cur:
            cur = word
        elif len(cur) + 1 + len(word) <= widths[i]:
            cur += " " + word
        else:
            lines.append(cur)
            i += 1
            assert i < len(widths), f"too long: {text!r}"
            cur = word
        assert len(cur) <= widths[i], f"word too long: {text!r}"
    return lines + [cur]


def asc(s, n):
    assert len(s) <= n, f"{s!r} > {n}"
    return s.ljust(n).encode("ascii")


def edits(rom):
    """[(file offset, bytes)] for the charmap, the strings and the questions."""
    out = [(CHARMAP, charmap())]
    for slot, cells, en in _rows(HERE / "strings.tsv", 3):
        off = STRINGS + 32 * int(slot)
        dest = rom[off] | rom[off + 1] << 8
        n = rom[off + 2] | rom[off + 3] << 8
        assert int(cells) == n, slot
        if dest >> 6 == 4 and n == 28:    # header row: cols 2-29, centred (the 28 blanks clear older text)
            dest, en = 0x104, en.center(28)
        out.append((off, dest.to_bytes(2, "little") + n.to_bytes(2, "little") + asc(en, n)))
    rows = _rows(HERE / "questions.tsv", 5)
    assert [int(r[0]) for r in rows] == list(range(100))
    for k, q, *answers in rows:
        lines = wrap(q, [Q_FIRST, Q_CELLS, Q_CELLS])
        lines[0] = " " + lines[0]     # the original keeps one blank after the question number
        body = b"".join(asc(l, Q_CELLS) for l in lines + [""] * (Q_LINES - len(lines)))
        body += b"".join(asc(a, A_CELLS) for a in answers)
        out.append((QUESTIONS + 160 * int(k), body))
    out.append((PROF_DATA, prof_values()))
    return out


# Hero profile values (throws, bats, favourite colour): 16x16 glyphs 左 右 両 白 赤 黄 緑 青 紫 黒 金 (BG3 tiles
# $C0 + 4g) -> words in this font, drawn by prof_put (asm/names.s, hooks $02:DC57 / $02:DCE0). Per glyph g, 32
# bytes at PROF_DATA + 32g: map words of the top row for cells c-4..c+3 (c = the glyph's left cell; only c-2..c+3
# are written, clearing the field), then the bottom row.
PROF_DATA = 0x11F000   # $23:F000
PROF_VALUES = ["Left", "Right", "Both", "White", "Red", "Yellow", "Green", "Blue", "Purple", "Black", "Gold"]


def prof_values():
    out = bytearray()
    for word in PROF_VALUES:
        assert len(word) <= 6, word
        cells = [None] * 8
        x0 = 2 + (6 - len(word)) // 2
        for i, ch in enumerate(word):
            cells[x0 + i] = 0x2200 + code(ch)
        for bottom in (0, 1):
            out += b"".join((0 if c is None else c + bottom).to_bytes(2, "little") for c in cells)
    return bytes(out)
