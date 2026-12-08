"""Super Famista 1: player records (32 bytes each from file 0x8000, bank $01).

Name = 5 cells of (glyph, mark) bytes; glyph code = BG3 font tile - 0x60, mark 0x67 = dakuten, 0x68 = handakuten.
    python3 -X utf8 tools/sf1_roster.py            # dump work/sf1_roster.tsv (index, offset, raw hex, kana)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Super Famista (Japan).sfc"
BASE, SIZE = 0x8000, 32

# font tiles 0x60.. as read off the VRAM dump (docs/re/sf1.md); '_' = unused/blank cell
GLYPHS = ("　あいうえおかきくけこさしすせそ"
          "たちつてとなにぬねのはひふへほま"
          "みむめもやゆよらりるれろわをんっ"
          "ゃゅょ_アイウエオカキクケコサシ"
          "スセソタチツテトナニヌネノハヒフ"
          "ヘホマミムメモヤユヨラリルレロワ"
          "ヲンッャュョー")
DAKU = dict(zip("かきくけこさしすせそたちつてとはひふへほカキクケコサシスセソタチツテトハヒフヘホウ",
                "がぎぐげござじずぜぞだぢづでどばびぶべぼガギグゲゴザジズゼゾダヂヅデドバビブベボヴ"))
HANDAKU = dict(zip("はひふへほハヒフヘホ", "ぱぴぷぺぽパピプペポ"))


def decode_name(b):
    out = []
    for i in range(0, 10, 2):
        g, m = b[i], b[i + 1]
        if g >= len(GLYPHS) or GLYPHS[g] == "_" or m not in (0, 0x67, 0x68):
            return None
        c = GLYPHS[g]
        if m:
            c = (DAKU if m == 0x67 else HANDAKU).get(c)
            if c is None:
                return None
        out.append(c)
    return "".join(out).rstrip("　")


def encode_name(s):
    inv = {c: (i, 0) for i, c in enumerate(GLYPHS) if c != "_"}
    for d, base in ((DAKU, 0x67), (HANDAKU, 0x68)):
        inv.update({v: (GLYPHS.index(k), base) for k, v in d.items()})
    cells = [inv[c] for c in s.ljust(5, "　")]
    return bytes(x for cell in cells for x in cell)


def records(rom):
    i = 0
    while True:
        off = BASE + i * SIZE
        name = decode_name(rom[off:off + 10])
        if not name:
            return
        yield i, off, rom[off:off + SIZE], name
        i += 1


if __name__ == "__main__":
    rom = ROM.read_bytes()
    out = ROOT / "work/sf1_roster.tsv"
    out.parent.mkdir(exist_ok=True)
    rows = list(records(rom))
    for i, off, raw, name in rows:
        assert encode_name(name) == raw[:10], (i, name)
    out.write_text("".join(f"{i}\t{off:06x}\t{raw.hex()}\t{name}\n" for i, off, raw, name in rows), encoding="utf-8")
    print(len(rows), "records, ends at", hex(BASE + len(rows) * SIZE), "->", out)
