"""Dream FA dialogue in English: fa_script.txt re-encoded with an 8x16 Spleen sheet that replaces the owner scene's
BG3 font (LZ 0x24A6A5: codes c / c+$10, rows $x0 with x even). Scripts go to free space and their pointers move;
the four `LDA #$DBxx` replies stay in their bank $86 region."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import gfxtext
import sf5_script

FONT = sf5_script.FONT
SCRIPT = Path(__file__).with_name("fa_script.txt")
CHARS = " ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789.,!?'-:;&$()\""
CODES = [r * 32 + i for r in range(8) for i in range(16)]   # 128 cells
CODE = dict(zip(CHARS, CODES))
REPLIES = (0x35AAB, 0x35B80)   # original bank $86 region of the replies


def read():
    """{original offset: script text}."""
    out, cur = {}, None
    for line in SCRIPT.read_text(encoding="utf-8").splitlines():
        if line.startswith("@"):
            cur = int(line[1:], 16)
            out[cur] = ""
        elif line and not line.startswith("#"):
            out[cur] += line
    return out


def encode(text, width):
    """Text -> bytes; checks line width (cells) and 3 lines a page."""
    out, line, lines, w = bytearray(), "", 1, width
    i = 0
    while i < len(text):
        ch = text[i]
        if ch == "{":
            j = text.index("}", i)
            b = bytes.fromhex(text[i + 1:j])
            if b[0] == 0xF9:
                w = 12 if b[1] == 4 else width
            if b[0] in (0xFA, 0xF3, 0xF9):
                lines = 1
            out += b
            i = j + 1
            continue
        if ch == "/":
            assert len(line) <= w, f"too wide ({len(line)} > {w}): {line!r}"
            out.append(0xFE)
            line, lines = "", lines + 1
        else:
            assert lines <= 3, f"4th line: {text[:i + 1]!r}"
            out.append(CODE[ch])
            line += ch
        i += 1
    assert len(line) <= w, line
    return bytes(out)


def scripts():
    """{original offset: bytes}."""
    return {off: encode(t, 8 if off < REPLIES[1] else 16) for off, t in read().items()}


def font(b):
    """Spleen glyphs: ink 3, shadow 1 right and below, as the Japanese."""
    f = gfxtext.bdf()
    for ch, c in CODE.items():
        g = f[ch] if ch != " " else []
        w = len(g[0]) if g else 0
        x0 = max(0, (7 - w) // 2)
        cell = [[0] * 8 for _ in range(16)]
        ink = {(x0 + x, y) for y, row in enumerate(g) for x, p in enumerate(row) if p == "#" and x0 + x < 8}
        for x, y in ink:
            for dx, dy in ((1, 0), (0, 1), (1, 1)):
                if x + dx < 8 and y + dy < 16 and (x + dx, y + dy) not in ink:
                    cell[y + dy][x + dx] = 1
        for x, y in ink:
            cell[y][x] = 3
        for half in (0, 1):
            t = (c + 16 * half) * 16
            for y in range(8):
                row = cell[8 * half + y]
                b[t + 2 * y] = sum((row[x] & 1) << (7 - x) for x in range(8))
                b[t + 2 * y + 1] = sum((row[x] >> 1) << (7 - x) for x in range(8))


def edits():
    """{lz src: [fn]} for the sheet."""
    return {FONT: [font]}


def apply(rom, orig, space):
    """Write the scripts: replies in place (bank $86, LDA #imm pointers), the rest in free space."""
    sc = scripts()
    at = {}
    lo, hi = REPLIES
    pos = lo
    for off in sorted(o for p, n, o in sf5_script.entries(orig) if n == 2):
        at[off] = pos
        pos += len(sc[off])
    assert pos <= hi, f"replies: {pos - hi} bytes over"
    rom[lo:hi] = b"\xff" * (hi - lo)
    for off, data in sc.items():
        if off not in at:
            at[off] = space.take(len(data))
        rom[at[off]:at[off] + len(data)] = data
    for p, n, off in sf5_script.entries(orig):
        a = at[off]
        rom[p:p + 2] = (0x8000 | a & 0x7FFF).to_bytes(2, "little")
        if n == 3:
            rom[p + 2] = 0x80 | a >> 15
        else:
            assert a >> 15 == off >> 15, f"{off:#x}: LDA #imm script must stay in its bank"
