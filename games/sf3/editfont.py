"""SF3 edit-team names in English: an 8x16 font over the kana codes $00-$9E of the edit font block (LZ $99:E90F,
docs/re/sf3.md), and the 5-code names of games/sf3/edit_names.tsv. The rename grid shows codes $00-$9E in order,
5 per row (45 left, 35 right), so CHARS is laid out in rows of 5."""
from pathlib import Path

from sf2mod import load

HERE = Path(__file__).parent
_bdf = load("text")._bdf   # Spleen 8x16, shared with SF2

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


def glyph_tiles(ch, shadow=3):
    """Two 2bpp tiles (top, bottom): colour 1 = glyph, colour `shadow` (3, or 2 as the profile labels) = drop shadow
    one pixel right and down."""
    rows = list(_bdf()[ord(ch)])
    out = bytearray(32)
    for y in range(16):
        g = rows[y]
        up = rows[y - 1] if y else 0
        sh = ((g >> 1) | up | (up >> 1)) & ~g & 0xFF
        lo, hi = g | (sh if shadow & 1 else 0), (sh if shadow & 2 else 0)
        out[y * 2:y * 2 + 2] = bytes((lo, hi))
    return bytes(out)


# Scouting-profile labels: 16x16 glyphs (code g = tiles g, g+1 left column, g+2, g+3 right), two letters each, drawn
# by `LDA #$22gg` immediates in $05:AF80-B296 (gfx.PROFILE_CODE repoints the shared 打 / 率 sites to spare glyphs).
PROFILE = {0xC8: "yo",                                   # 歳: (24yo)
           0xC4: "RH", 0xC0: "LH", 0xF4: "SW",           # 右 左 両 (hand table $05:B01A)
           0xCC: "P ", 0xE8: "B ",                       # 投, bats suffix (was 打; 球 unused): RHP RHB
           0xD4: "AV", 0xE4: "G ",                       # 打率: AVG
           0xD0: "HR",                                   # 本
           0xF8: "RB", 0xD8: "I ",                       # 打点 (塁 unused): RBI
           0xDC: "  ", 0xE0: "ER", 0xEC: "A ",           # 防御率 (速 unused): ERA
           0xB0: "SP", 0xB4: "D ", 0xB8: "ST", 0xBC: "M "}   # 走力 スタミナ


def font(block):
    """Edit the decompressed font block in place (codes $00-$9E, profile glyphs)."""
    for i, ch in enumerate(CHARS):
        block[2 * i * 16:2 * i * 16 + 32] = glyph_tiles(ch)
    for g, two in PROFILE.items():
        for k, ch in enumerate(two):
            block[(g + 2 * k) * 16:(g + 2 * k) * 16 + 32] = glyph_tiles(ch, shadow=2)


def names():
    """{file offset of a record: 5 codes} from games/sf3/edit_names.tsv."""
    out = {}
    for line in (HERE / "edit_names.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            off, _g, _s, _jp, en, *_ = line.split("\t")
            out[int(off, 16)] = encode(en)
    return out
