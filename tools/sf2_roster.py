"""Super Famista 2: player records (32 bytes each from file 0x27E40, CPU $04:FE40 .. $05:BCBF; 500 records).

Bytes 0 = slot in team, 0x0C = team. Bytes 2-11 = name: 5 font codes (16-bit LE, 8x16 kana font at $7F:0000,
code*16 = byte offset), or FFFF at 2-3 = kanji name image (team block $7F:team*$1000, slot*160) with the reading
in 4 codes at bytes 4-11 (0 = blank).
    python3 -X utf8 tools/sf2_roster.py            # dump work/sf2_roster.tsv (index, offset, team, slot, kanji?, kana)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Super Famista 2 (Japan).sfc"
BASE, SIZE, COUNT = 0x27E40, 32, 500

ROW = ("　あいうえおかきくけこさしすせそ"
       "たちつてとなにぬねのはひふへほま"
       "みむめもやゆよわんらりるれろぁぃ"
       "ぅぇぉゃゅょっーを_「」、。！？")
DAKU = "がぎぐげござじずぜぞだぢづでど"
HANDAKU_ROW = "ばびぶべぼぱぴぷぺぽ"


def _table():
    t = {}
    for i, c in enumerate(ROW):
        if c != "_":
            t[2 * i] = c
            t[0x80 + 2 * i] = chr(ord(c) + 0x60) if "ぁ" <= c <= "ん" else c
    for i, c in enumerate(DAKU):
        t[0x10C + 2 * i] = c
        t[0x18C + 2 * i] = chr(ord(c) + 0x60)
    for i, c in enumerate(HANDAKU_ROW):
        t[0x134 + 2 * i] = c
        t[0x1B4 + 2 * i] = chr(ord(c) + 0x60)
    for i in range(10):
        t[0x1C8 + 2 * i] = str(i)
    t[0x1DC] = "・"
    t[0xEE] = t[0x6E] = "ー"
    return t


CODES = _table()


def decode(codes):
    s = "".join(CODES.get(c, "?") for c in codes if c)
    return s.rstrip("　")


def records(rom):
    for i in range(COUNT):
        off = BASE + i * SIZE
        b = rom[off:off + SIZE]
        w = [b[k] | b[k + 1] << 8 for k in range(2, 12, 2)]
        kanji = w[0] == 0xFFFF
        yield i, off, b, kanji, decode(w[1:] if kanji else w)


if __name__ == "__main__":
    rom = ROM.read_bytes()
    out = ROOT / "work/sf2_roster.tsv"
    out.parent.mkdir(exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        for i, off, b, kanji, kana in records(rom):
            f.write(f"{i}\t{off:06X}\t{b[0x0C]:02X}\t{b[0]:02X}\t{'K' if kanji else '-'}\t{kana}\n")
    print(out)
