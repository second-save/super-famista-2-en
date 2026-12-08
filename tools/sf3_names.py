"""Super Famista 3 kanji-team names: draft games/sf3/names.tsv from SF2's (byte-identical name images), and a
sheet of the images that need reading.

    python3 -X utf8 tools/sf3_names.py draft       # writes games/sf3/names.tsv rows (team, slot, jp, en); keeps rows already there
    /usr/local/bin/python3 tools/sf3_names.py sheet OUT.png   # the rows still marked TODO, zoomed, with their keys
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from famlz import decompress

SF3 = ROOT / "rom/Super Famista 3 (Japan).sfc"
SF2 = ROOT / "rom/Super Famista 2 (Japan).sfc"
TSV = ROOT / "games/sf3/names.tsv"
TEAM_TABLE, KANJI_TEAMS = 0x83BC, 13           # $01:83BC, 4 bytes per team (addr, bank); teams 0-12 are images
SF2_TABLE, SF2_REC, SF2_COUNT = 0x68D5, 0x27E40, 500


def block(rom, table, t):
    e = table + 4 * t
    return decompress(rom, (rom[e + 2] & 0x7F) << 15 | (rom[e] | rom[e + 1] << 8) & 0x7FFF)[0]


def images():
    """{(team, slot): 160-byte image} for SF3's kanji teams."""
    rom = SF3.read_bytes()
    out = {}
    for t in range(KANJI_TEAMS):
        b = block(rom, TEAM_TABLE, t)
        assert len(b) == 2880, t
        for k in range(18):
            out[t, k] = b[k * 160:(k + 1) * 160]
    return out


def sf2_names():
    """{image: (jp, en)} from SF2's blocks and games/sf2/names.tsv."""
    rom = SF2.read_bytes()
    rows = {}
    for line in (ROOT / "games/sf2/names.tsv").read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.startswith("#"):
            idx, jp, en, *_ = line.split("\t")
            rows[int(idx)] = (jp, en)
    out = {}
    for i in range(SF2_COUNT):
        r = rom[SF2_REC + i * 32:SF2_REC + i * 32 + 32]
        if r[2:4] == b"\xff\xff" and r[:4] != b"\xff" * 4:
            img = block(rom, SF2_TABLE, r[0x0C])[r[0] * 160:(r[0] + 1) * 160]
            out.setdefault(img, rows[i])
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
    old, known = read_tsv(), sf2_names()
    lines = ["# team\tslot\tjapanese\tenglish\tnote",
             "# Kanji teams 0-12 (name images, LZ blocks at $01:83BC). Rows from SF2 where the image is identical;",
             "# TODO rows are new players, read off `tools/sf3_names.py sheet`. Rules: glossary.md \"Player names\"."]
    for (t, k), img in images().items():
        row = old.get((t, k)) or ((*known[img], "sf2") if img in known else ("?", "TODO"))
        lines.append("\t".join((str(t), str(k), *row)))
    TSV.parent.mkdir(exist_ok=True)
    TSV.write_text("\n".join(lines) + "\n", encoding="utf-8")


def sheet(out):
    from PIL import Image, ImageDraw
    todo = [key for key, row in read_tsv().items() if row[1] == "TODO"]
    imgs = images()
    w, h, z = 40, 16, 4
    canvas = Image.new("L", (2 * (w * z + 70), ((len(todo) + 1) // 2) * (h * z + 6)), 255)
    draw = ImageDraw.Draw(canvas)
    for n, key in enumerate(todo):
        b = imgs[key]
        x0, y0 = (n % 2) * (w * z + 70), (n // 2) * (h * z + 6)
        draw.text((x0, y0 + 20), f"{key[0]},{key[1]}", fill=0)
        for half in range(2):
            for t in range(5):
                tile = b[(half * 5 + t) * 16:(half * 5 + t + 1) * 16]
                for y in range(8):
                    for x in range(8):
                        if (tile[2 * y] | tile[2 * y + 1]) >> (7 - x) & 1:
                            draw.rectangle((x0 + 60 + (t * 8 + x) * z, y0 + (half * 8 + y) * z,
                                            x0 + 60 + (t * 8 + x) * z + z - 1, y0 + (half * 8 + y) * z + z - 1), fill=0)
    canvas.save(out)
    print(out, len(todo))


if __name__ == "__main__":
    draft() if sys.argv[1] == "draft" else sheet(sys.argv[2])
