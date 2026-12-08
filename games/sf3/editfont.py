"""SF3 edit-team names in English: an 8x16 font over the kana codes $00-$9E of the edit font block (LZ $99:E90F,
docs/re/sf3.md), and the 5-code names of games/sf3/edit_names.tsv. The rename grid shows codes $00-$9E in order,
5 per row (45 left, 35 right), so CHARS is laid out in rows of 5."""
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1] / "games/sf2"))
from text import _bdf  # noqa: E402  (Spleen 8x16, shared with SF2)

FONT_BLOCK = 0x0CE90F
SPACE = 0xA0
CHARS = ("ABCDE" "FGHIJ" "KLMNO" "PQRST" "UVWXY" "Z.-'&" "01234" "56789" "!?:/+"   # left block, codes $00-$58
         "abcde" "fghij" "klmno" "pqrst" "uvwxy" "z,()#" "*\"=@%")               # right block, codes $5A-$9E
assert len(CHARS) == 80 and len(set(CHARS)) == 80


def code(ch):
    return SPACE if ch == " " else 2 * CHARS.index(ch)


def encode(name):
    assert len(name) <= 5, name
    return bytes(code(c) for c in name.ljust(5))


def glyph_tiles(ch):
    """Two 2bpp tiles (top, bottom): colour 1 = glyph, colour 3 = drop shadow one pixel right and down."""
    rows = list(_bdf()[ord(ch)])
    out = bytearray(32)
    for y in range(16):
        g = rows[y]
        up = rows[y - 1] if y else 0
        shadow = ((g >> 1) | up | (up >> 1)) & ~g & 0xFF
        lo, hi = g | shadow, shadow
        out[y * 2:y * 2 + 2] = bytes((lo, hi))
    return bytes(out)


def font(block):
    """Edit the decompressed font block in place (codes $00-$9E)."""
    for i, ch in enumerate(CHARS):
        block[2 * i * 16:2 * i * 16 + 32] = glyph_tiles(ch)


def names():
    """{file offset of a record: 5 codes} from games/sf3/edit_names.tsv."""
    out = {}
    for line in (HERE / "edit_names.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            off, _g, _s, _jp, en, *_ = line.split("\t")
            out[int(off, 16)] = encode(en)
    return out
