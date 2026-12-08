"""Picture of every SF4 string a strlog4.lua run logged, drawn from the VRAM dumped after it (to read them).

    /usr/local/bin/python3 tools/strsheet4.py LOGDIR OUT.png [ROM]
Each row: src offset, kind, then the string's tiles (k=b: one 8x8 row; b2: tile over tile+1; w: word tiles).
"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]


def tile_px(vram, base, t):
    a = (base + t * 16) & 0xFFFF
    b = vram[a:a + 16]
    return [[(b[2 * y] >> (7 - x) & 1) | (b[2 * y + 1] >> (7 - x) & 1) << 1 for x in range(8)] for y in range(8)]


def strings(rom, logdir):
    """[(src, kind, ee, dump prefix, [rows of tile numbers])] in log order, first sighting of each src only."""
    out, seen = [], set()
    for line in (Path(logdir) / "log.txt").read_text().splitlines():
        m = re.match(r"str f\d+ k=(\w+) src=(\w+) x=\w+ ee=(\w+) caller=\w+ dump=(\w+)", line)
        if not m or m[2] in seen:
            continue
        seen.add(m[2])
        kind, src, ee = m[1], int(m[2], 16), int(m[3], 16)
        if kind == "w":
            n = rom[src] | rom[src + 1] << 8
            tiles = [(rom[src + 2 + 2 * i] | rom[src + 3 + 2 * i] << 8 | ee) & 0x3FF for i in range(n)]
            rows = [tiles]
        else:
            n = rom[src]
            tiles = [(rom[src + 1 + i] | ee) & 0x3FF for i in range(n)]
            rows = [tiles, [t + 1 for t in tiles]] if kind == "b2" else [tiles]
        prefix = Path(logdir) / m[4]
        if not prefix.with_suffix(".vram.bin").exists():   # the run ended first: use its last dump
            dumps = sorted(Path(logdir).glob("ppu_*.vram.bin"))
            if not dumps:
                continue
            prefix = dumps[-1].with_suffix("").with_suffix("")
        out.append((src, kind, ee, str(prefix), rows))
    return out


def main(logdir, png, rom_path=ROOT / "rom/Super Famista 4 (Japan) (Rev 1).sfc"):
    rom = Path(rom_path).read_bytes()
    items = strings(rom, logdir)
    z, w = 3, 40
    img = Image.new("RGB", (120 + w * 8 * z, sum(len(r) * 8 * z + 6 for *_, r in items) + 10), (255, 255, 255))
    draw = ImageDraw.Draw(img)
    y0 = 4
    colours = [(255, 255, 255), (0, 0, 0), (120, 120, 120), (200, 120, 120)]
    for src, kind, ee, prefix, rows in items:
        vram = Path(prefix + ".vram.bin").read_bytes()
        base = int(re.search(r"layers\[2\]\.chrAddress=(\d+)", Path(prefix + ".ppu.txt").read_text())[1]) * 2
        draw.text((2, y0 + 4), f"{src:06x} {kind}", fill=(0, 0, 255))
        for r, tiles in enumerate(rows):
            for i, t in enumerate(tiles[:w]):
                for y, row in enumerate(tile_px(vram, base, t)):
                    for x, v in enumerate(row):
                        if v:
                            X, Y = 120 + (i * 8 + x) * z, y0 + (r * 8 + y) * z
                            draw.rectangle((X, Y, X + z - 1, Y + z - 1), fill=colours[v])
        y0 += len(rows) * 8 * z + 6
    img.save(png)
    print(png, len(items))


if __name__ == "__main__":
    main(*sys.argv[1:])
