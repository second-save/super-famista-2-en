"""Super Famista 5 kanji-team names: draft games/sf5/names.tsv from SF2-SF4 names whose image has the same glyph
shape, and a sheet of the images still to read. Same 40x16 outlined images as SF4 (docs/re/sf5.md "Player names").

    python3 -X utf8 tools/sf5_names.py draft          # writes games/sf5/names.tsv (block, slot, jp, en); keeps rows there
    /usr/local/bin/python3 tools/sf5_names.py sheet OUT.png [B,K..]   # TODO rows (or the given keys), zoomed
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from famlz import decompress
import sf4_names
from sf4_names import pixels, shape

SF5 = ROOT / "rom/Super Famista 5 (Japan).sfc"
TSV = ROOT / "games/sf5/names.tsv"
# $87:9C3A (current teams, $7F:1000 + $1000 * i) and $87:9F11 (OB teams, team ids $1C-$23): blocks 15-18 here.
# $87:A407 reloads blocks 0-13 from the same sources.
LOADERS = ((0x39C3A, 0x39D03, 0), (0x39F11, 0x39F4B, 15))


def blocks(rom):
    """[(block index, source file offset, loader offset)]."""
    out = []
    for lo, hi, base in LOADERS:
        for m in re.finditer(rb"\xa0(..)\xa9(.)\x00\xa2(..)\x22\x4f\x80\x87", rom[lo:hi], re.S):
            a, b, dst = int.from_bytes(m[1], "little"), m[2][0], int.from_bytes(m[3], "little")
            out.append((base + (dst - 0x1000) // 0x1000, (b & 0x7F) << 15 | a & 0x7FFF, lo + m.start()))
    return out


def images():
    """{(block, slot): 160-byte image} (non-blank only)."""
    rom = SF5.read_bytes()
    out = {}
    for t, src, _ in blocks(rom):
        data = decompress(rom, src)[0]
        for k in range(len(data) // 160):
            img = data[k * 160:(k + 1) * 160]
            if any(img):
                out[t, k] = img
    return out


def known():
    """{fill-pixel shape: (jp, en)}: SF4's table first (same outlined style), then SF2/SF3's."""
    rows = sf4_names.read_tsv()
    out = {shape(pixels(img, 1)): rows[key][:2] for key, img in sf4_names.images().items()
           if key in rows and rows[key][1] != "TODO"}
    for s, row in sf4_names.known().items():
        out.setdefault(s, row)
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
    lines = ["# block\tslot\tjapanese\tenglish\tnote",
             "# Kanji teams (name images, LZ blocks loaded by $87:9C3A / $87:9F11). Rows from SF2-SF4 where the glyph",
             "# shape matches; TODO rows are read off `tools/sf5_names.py sheet`. Rules: glossary.md \"Player names\"."]
    for (t, k), img in images().items():
        s = shape(pixels(img, 1))
        row = old.get((t, k)) or ((*names[s], "sf4") if s in names else ("?", "TODO"))
        lines.append("\t".join((str(t), str(k), *row)))
    TSV.parent.mkdir(exist_ok=True)
    TSV.write_text("\n".join(lines) + "\n", encoding="utf-8")


def sheet(out, keys=None):
    sf4_names.SF4, sf4_names.TSV = SF5, TSV   # reuse SF4's sheet over SF5's images and table
    sf4_names.images, sf4_names.read_tsv = images, read_tsv
    sf4_names.sheet(out, keys)


if __name__ == "__main__":
    if sys.argv[1] == "draft":
        draft()
    else:
        keys = [tuple(map(int, k.split(","))) for k in sys.argv[3:]] or None
        sheet(sys.argv[2], keys)
