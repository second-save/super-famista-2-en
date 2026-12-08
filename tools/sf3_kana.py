"""Super Famista 3 edit-team name codes: the kana font (LZ $99:E90F; code c = tiles $200+c, +1) and the records
that carry 5 codes (bytes 3-7): the three EDIT teams' defaults and the scouting pool.

    python3 -X utf8 tools/sf3_kana.py      # print offset, team/region, slot, position, kana for every record
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "rom/Super Famista 3 (Japan).sfc"

KANA = ("あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよわんらりるれろ"
        "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽぁぃぅぇぉゃゅょっー")
CODE = {2 * i: c for i, c in enumerate(KANA)} | {0xA0: "　"}
EDIT_TEAMS = [0x5CA5, 0x5FC5, 0x62A5]                     # team ids $1A $1C $1E ($320 apart): 18 named records each
POOL = (0x2D662, 0x2EA82)                                 # scouting candidates, 32-byte records


def decode(codes):
    return "".join(CODE.get(c, f"<{c:02x}>") for c in codes).rstrip("　")


def records(rom):
    """(file offset, group, slot, position, codes) for every record with a 5-code name."""
    for base in EDIT_TEAMS:
        for k in range(18):
            p = base + 32 * k
            yield p, rom[p], rom[p + 1], rom[p + 2], rom[p + 3:p + 8]
    for p in range(*POOL, 32):
        yield p, rom[p], rom[p + 1], rom[p + 2], rom[p + 3:p + 8]


if __name__ == "__main__":
    rom = ROM.read_bytes()
    for p, g, s, pos, codes in records(rom):
        print(f"{p:#07x}\t{g:#04x}\t{s}\t{pos}\t{decode(codes)}")
