"""SF1 post-game newspaper (Mode 7) text: (tile, mark) byte pairs. Tile = roster glyph code + $0C;
mark $01 = none, $3C = dakuten, $3B = handakuten.
    python3 -X utf8 tools/m7text.py START_HEX END_HEX [PAIRS_PER_LINE]   dump ROM text
"""
import sys

KANA = "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
DAKU = dict(zip("かきくけこさしすせそたちつてとはひふへほ", "がぎぐげござじずぜぞだぢづでどばびぶべぼ"))
HANDA = dict(zip("はひふへほ", "ぱぴぷぺぽ"))
OTHER = {1: " "}


def char(m, t):
    if 13 <= t < 13 + len(KANA):
        c = KANA[t - 13]
    elif 2 <= t <= 11:
        c = str(t - 2)
    else:
        c = OTHER.get(t, "{%02x}" % t)
    if m == 0x3C:
        return DAKU.get(c, c + "゛")
    if m == 0x3B:
        return HANDA.get(c, c + "゜")
    return c if m == 1 else "[%02x]%s" % (m, c)


def decode(b):
    return "".join(char(b[i + 1], b[i]) for i in range(0, len(b) - 1, 2))


if __name__ == "__main__":
    rom = open("rom/Super Famista (Japan).sfc", "rb").read()
    a, b = int(sys.argv[1], 16), int(sys.argv[2], 16)
    w = int(sys.argv[3]) if len(sys.argv) > 3 else 32
    for o in range(a, b, w * 2):
        print(hex(o), decode(rom[o:o + w * 2]))
