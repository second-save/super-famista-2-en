"""Super Famista 4 kanji-team names: draft games/sf4/names.tsv from SF2/SF3 names whose image has the same glyph
shape (SF4 images add an outline), and a sheet of the images still to read.

    python3 -X utf8 tools/sf4_names.py draft          # writes games/sf4/names.tsv (team, slot, jp, en); keeps rows there
    /usr/local/bin/python3 tools/sf4_names.py sheet OUT.png   # TODO rows, zoomed, with their keys
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from famlz import decompress
import sf3_names

SF4 = ROOT / "rom/Super Famista 4 (Japan) (Rev 1).sfc"
TSV = ROOT / "games/sf4/names.tsv"
LOADERS = (0x39312, 0x393D5)   # $87:9312..$93D4: LDY #addr / LDA #bank / LDX #$t000 / JSL $87:804F per team block


def blocks(rom):
    """[(team block index, source file offset, loader offset)]: block i lands at $7F:1000 + $1000 * i."""
    out = []
    for m in re.finditer(rb"\xa0(..)\xa9(.)\x00\xa2(..)\x22\x4f\x80\x87", rom[LOADERS[0]:LOADERS[1]], re.S):
        a, b, dst = int.from_bytes(m[1], "little"), m[2][0], int.from_bytes(m[3], "little")
        out.append(((dst - 0x1000) // 0x1000, (b & 0x7F) << 15 | a & 0x7FFF, LOADERS[0] + m.start()))
    return out


def images():
    """{(team, slot): 160-byte image} (non-blank only)."""
    rom = SF4.read_bytes()
    out = {}
    for t, src, _ in blocks(rom):
        data = decompress(rom, src)[0]
        for k in range(len(data) // 160):
            img = data[k * 160:(k + 1) * 160]
            if any(img):
                out[t, k] = img
    return out


def pixels(img, only=None):
    s = set()
    for r in range(16):
        half, y = divmod(r, 8)
        for c in range(5):
            tile = img[(half * 5 + c) * 16:(half * 5 + c + 1) * 16]
            for x in range(8):
                v = (tile[2 * y] >> (7 - x) & 1) | (tile[2 * y + 1] >> (7 - x) & 1) << 1
                if (v == only) if only else v:
                    s.add((r, c * 8 + x))
    return s


def shape(s):
    if not s:
        return frozenset()
    r0, c0 = min(r for r, _ in s), min(c for _, c in s)
    return frozenset((r - r0, c - c0) for r, c in s)


def known():
    """{glyph shape: (jp, en)} from SF3's and SF2's name tables."""
    rows = sf3_names.read_tsv()
    out = {shape(pixels(img)): rows[key][:2] for key, img in sf3_names.images().items()}
    for img, row in sf3_names.sf2_names().items():
        out.setdefault(shape(pixels(img)), row)
    return out


def read_tsv():
    rows = {}
    if TSV.exists():
        for line in TSV.read_text(encoding="utf-8").splitlines():
            if line.strip() and not line.startswith("#"):
                t, k, jp, en, *note = line.split("\t")
                rows[int(t), int(k)] = (jp, en, *note)
    return rows


def draft():
    old, names = read_tsv(), known()
    lines = ["# team\tslot\tjapanese\tenglish\tnote",
             "# Kanji teams (name images, LZ blocks loaded by $87:9312). Rows from SF2/SF3 where the glyph shape matches;",
             "# TODO rows are read off `tools/sf4_names.py sheet`. Rules: glossary.md \"Player names\"."]
    for (t, k), img in images().items():
        s = shape(pixels(img, 1))
        row = old.get((t, k)) or ((*names[s], "sf3") if s in names else ("?", "TODO"))
        lines.append("\t".join((str(t), str(k), *row)))
    TSV.parent.mkdir(exist_ok=True)
    TSV.write_text("\n".join(lines) + "\n", encoding="utf-8")


def sheet(out, keys=None):
    from PIL import Image, ImageDraw
    todo = keys or [key for key, row in read_tsv().items() if row[1] == "TODO"]
    imgs = images()
    w, h, z = 40, 16, 4
    canvas = Image.new("L", (2 * (w * z + 70), ((len(todo) + 1) // 2) * (h * z + 6)), 255)
    draw = ImageDraw.Draw(canvas)
    for n, key in enumerate(todo):
        x0, y0 = (n % 2) * (w * z + 70), (n // 2) * (h * z + 6)
        draw.text((x0, y0 + 20), f"{key[0]},{key[1]}", fill=0)
        for r, c in pixels(imgs[key], 1):
            draw.rectangle((x0 + 60 + c * z, y0 + r * z, x0 + 60 + c * z + z - 1, y0 + r * z + z - 1), fill=0)
    canvas.save(out)
    print(out, len(todo))


if __name__ == "__main__":
    if sys.argv[1] == "draft":
        draft()
    else:
        keys = [tuple(map(int, k.split(","))) for k in sys.argv[3:]] or None
        sheet(sys.argv[2], keys)
