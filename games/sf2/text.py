"""SF2 font text in English (docs/re/sf2.md "Font text"): ASCII 8x16 glyphs over the kana font, charmap byte = ASCII,
the 20 strings (games/sf2/strings.tsv) and the 100 personality-test records (games/sf2/questions.tsv).
Used by tools/build_sf2.py."""
from pathlib import Path

HERE = Path(__file__).parent
FONT_BLOCK = 0x0ECB79          # LZ $1D:CB79 -> $7F:0000, font codes $00-$FE (code c at c*16, 2 tiles)
CHARMAP, STRINGS, QUESTIONS = 0x2FB40, 0x2FD40, 0x2BCC0
Q_LINES, Q_FIRST, Q_CELLS, A_CELLS = 3, 22, 23, 18
SPLEEN = HERE.parents[1] / "tools/fonts/spleen-8x16.bdf"


def code(ch):
    """ASCII char -> font code (glyph for 0x20 + k at code 2k: tiles $200 + 2k / +1)."""
    o = ord(ch)
    assert 0x20 <= o <= 0x7E, repr(ch)
    return 2 * (o - 0x20)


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


def font(block):
    """Spleen 8x16 ASCII into the kana font block (colour 1 = bitplane 0)."""
    for o, rows in _bdf().items():
        at = code(chr(o)) * 16
        block[at:at + 32] = bytes(b for r in rows for b in (r, 0))


def charmap():
    """256 words: byte b in 0x20-0x7E -> its glyph's code, anything else -> blank (code 0 = space)."""
    out = bytearray(512)
    for b in range(0x20, 0x7F):
        out[2 * b:2 * b + 2] = code(chr(b)).to_bytes(2, "little")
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
    return out
