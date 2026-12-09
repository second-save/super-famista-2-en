"""SF5 Dream FA dialogue scripts (interpreter $86:F167, docs/re/sf5.md "Dialogue engine").

    python3 -X utf8 tools/sf5_script.py dump              # boxes: offset, layout, lines as hex (and widths)
    /usr/local/bin/python3 tools/sf5_script.py sheet OUT.png [FONT_LZ]   # every box drawn with its sheet, to read

Script bytes: < $F0 = font code (one 8x16 cell: tile c over c+$10), controls with their argument counts in ARGS.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from famlz import decompress

ROM = ROOT / "rom/Super Famista 5 (Japan).sfc"
# FF wait (box done), FE newline, FD end?, FC xx xx map position, FB next code is a 16x16 glyph, FA clear map,
# F9 n box layout n ($86:F20D), F8-F5 states, F4 n picture n, F3 clear the box.
ARGS = {0xFF: 0, 0xFE: 0, 0xFD: 0, 0xFC: 2, 0xFB: 1, 0xFA: 0, 0xF9: 1, 0xF8: 0, 0xF7: 0, 0xF6: 0, 0xF5: 0, 0xF4: 1,
        0xF3: 0}
REGIONS = [(0x35AAB, 0x35B80), (0x37309, 0x3777E)]   # script bytes ($86:DAAB.., $86:F309..)
FONT = 0x24A6A5   # owner's office BG3 sheet


def tokens(rom, lo, hi):
    """[(offset, bytes)]: one token per control (with args), per narrow code, per wide code (FB c)."""
    out, i = [], lo
    while i < hi:
        c = rom[i]
        n = 1 + ARGS[c] if c >= 0xF0 else 1
        assert c < 0xF0 or c in ARGS, f"unknown control {c:#x} at {i:#x}"
        out.append((i, rom[i:i + n]))
        i += n
    return out


def boxes(rom, lo, hi):
    """[(offset, layout, [lines of tokens], [controls])]: a box ends at FF."""
    out, layout, cur = [], None, None
    for off, tok in tokens(rom, lo, hi):
        if cur is None:
            cur = (off, layout, [[]], [])
            out.append(cur)
        c = tok[0]
        if c == 0xF9:
            layout = tok[1]
            cur = (cur[0], layout, cur[2], cur[3])
            out[-1] = cur
        if c == 0xFE:
            cur[2].append([])
        elif c == 0xFF:
            cur[3].append(tok)
            cur = None
        elif c >= 0xF0 and c != 0xFB:
            cur[3].append(tok)
        else:
            cur[2][-1].append(tok)
    return out


ROWS = ["　あいうえおかきくけこさしすせそ", "たちつてとなにぬねのはひふへほま", "みむめもやゆよらりるれろわをんが",
         "げぞだでどばっチムオナバッタピャ", "コマスボモドルゲーＦＡ１、。！？"]
JP = {0x20 * r + i: ch for r, row in enumerate(ROWS) for i, ch in enumerate(row)}
JP.update({0xA0 + 2 * i: ch for i, ch in enumerate("今戦力足選手獲得")})
JP.update({0xC0 + 2 * i: ch for i, ch in enumerate("夢最強作試合勝契")})
JP.update({0xE0 + 2 * i: ch for i, ch in enumerate("約金交渉人後負")})
# entry points: 24-bit tables $86:D41A (3), $86:D561 (4), $86:EC8F (11); LDA #imm at file offsets
TABLES = [(0x3541A, 3), (0x35561, 4), (0x36C8F, 11)]
IMMS = [0x35606, 0x355D4, 0x3564F, 0x35752]


def entries(rom):
    """[(pointer file offset, size 2|3, script file offset)]."""
    out = [(t + 3 * k, 3, 0x30000 + (int.from_bytes(rom[t + 3 * k:t + 3 * k + 2], "little") & 0x7FFF))
           for t, n in TABLES for k in range(n)]
    out += [(i, 2, 0x30000 + (int.from_bytes(rom[i:i + 2], "little") & 0x7FFF)) for i in IMMS]
    return out


def decode(rom, off):
    """Script at off -> readable text: JP chars, {XX} controls, / newline; ends after FF/FD that closes it."""
    s, i = "", off
    while True:
        c = rom[i]
        if c == 0xFB:
            s += JP.get(rom[i + 1], f"[{rom[i + 1]:02X}]")
            i += 2
        elif c == 0xFE:
            s += "/"
            i += 1
        elif c >= 0xF0:
            n = ARGS[c]
            s += "{" + rom[i:i + 1 + n].hex(" ").upper() + "}"
            i += 1 + n
            if c == 0xFD or (c == 0xFF and off < 0x36000):
                return s, i
        else:
            s += JP.get(c, f"[{c:02X}]")
            i += 1


def width(line):
    return sum(2 if t[0] == 0xFB else 1 for t in line)


def dump():
    rom = ROM.read_bytes()
    for lo, hi in REGIONS:
        for off, layout, lines, ctl in boxes(rom, lo, hi):
            ws = [width(l) for l in lines if l]
            print(f"{off:06x} L{layout} w={ws} ctl={' '.join(t.hex() for t in ctl)}")


def sheet(out, font=FONT):
    from PIL import Image, ImageDraw
    rom = ROM.read_bytes()
    f = decompress(rom, font)[0]

    def px(t, x, y):
        b = f[t * 16:t * 16 + 16]
        return (b[2 * y] >> (7 - x) & 1) | (b[2 * y + 1] >> (7 - x) & 1) << 1
    bx = [b for lo, hi in REGIONS for b in boxes(rom, lo, hi)]
    z, rowh = 2, 18
    h = sum(len(l) for _, _, l, _ in bx) * rowh * z + len(bx) * 6 * z
    img = Image.new("L", (300 * z, h), 255)
    d = ImageDraw.Draw(img)
    y = 0
    for off, layout, lines, ctl in bx:
        d.text((0, y), f"{off:05x}", fill=0)
        for line in lines:
            x = 60
            for tok in line:
                codes = [tok[1]] if tok[0] == 0xFB else [tok[0]]
                cells = [(codes[0], 0), (codes[0] + 1, 8)] if tok[0] == 0xFB else [(codes[0], 0)]
                for c, dx in cells:
                    for half in (0, 1):
                        for yy in range(8):
                            for xx in range(8):
                                if px(c + 16 * half, xx, yy):
                                    X, Y = (x + dx + xx) * z, y + (half * 8 + yy) * z
                                    d.rectangle((X, Y, X + z - 1, Y + z - 1), fill=0)
                x += 16 if tok[0] == 0xFB else 8
            y += rowh * z
        y += 6 * z
    img.save(out)
    print(out, len(bx))


if __name__ == "__main__":
    if sys.argv[1] == "dump":
        dump()
    elif sys.argv[1] == "jp":
        rom = ROM.read_bytes()
        for p, n, off in sorted(entries(rom), key=lambda e: e[2]):
            print(f"@{off:05X} ({p:05X})\n{decode(rom, off)[0]}\n")
    else:
        sheet(sys.argv[2], int(sys.argv[3], 0) if len(sys.argv) > 3 else FONT)
