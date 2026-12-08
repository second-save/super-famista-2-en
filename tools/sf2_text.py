"""Super Famista 2 font-text strings (BG3 8x16 kana font), drawn by $04:98E4.

String slot k at $05:FD40 + 32*k (caller's X): word = BG3 map buffer offset ($7E:D000 + it), word = length, then `length` char bytes.
Char byte c -> tile word $05:FB40[c] (font code: tile = $200 + code, top half; +1 = bottom half), plus the
caller's attribute in DP $02.
    python3 -X utf8 tools/sf2_text.py      # dump work/sf2_text.tsv (offset, dest, text)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sf2_roster import CODES, ROM  # noqa: E402

CHARMAP, STRINGS = 0x2FB40, 0x2FD40


def charmap(rom):
    return [rom[CHARMAP + 2 * c] | rom[CHARMAP + 2 * c + 1] << 8 for c in range(256)]


def char(code):
    return CODES.get(code, f"[{code:X}]")


SLOTS = 20  # 32-byte slots (X = 0, $20 .. $260 in the 16 callers)


def strings(rom):
    cm = charmap(rom)
    for k in range(SLOTS):
        off = STRINGS + 32 * k
        dest = rom[off] | rom[off + 1] << 8
        n = rom[off + 2] | rom[off + 3] << 8
        yield off, dest, "".join(char(cm[c]) for c in rom[off + 4:off + 4 + n])


if __name__ == "__main__":
    rom = ROM.read_bytes()
    out = Path(__file__).resolve().parents[1] / "work/sf2_text.tsv"
    with open(out, "w", encoding="utf-8") as f:
        for off, dest, s in strings(rom):
            f.write(f"{off:06X}\t{dest:04X}\t{s}\n")
    print(out)
