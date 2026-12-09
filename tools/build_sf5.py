"""Build the English Super Famista 5: python3 -X utf8 tools/build_sf5.py [--identity]  -> build/sf5_en.sfc

The original is 2.5 MB (LoROM, header size $0C); the build pads it to 3 MB and uses the new 0.5 MB (banks $D0-$DF)
for edited LZ blocks that no longer fit in place. Recon: docs/re/sf5.md.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_rom import check
from famlz import decompress
from namefont import fits16, render16
import sf5_names
from lzbuild import Space, place, relocate, repoint_ldy, strings
sys.path.insert(0, str(ROOT / "games/sf5"))
import gfx
import text
import fa
import trivia
import stampfont
import editor
import paper

ORIG = ROOT / "rom/Super Famista 5 (Japan).sfc"
OUT = ROOT / "build/sf5_en.sfc"
SIZE = 0x300000
FREE = [(0x280000, SIZE)]


def team_blocks(rom, orig, space):
    """Kanji teams: their 23 name images redrawn in English (outlined like the originals)."""
    names = sf5_names.read_tsv()
    for t, src, ldy in sf5_names.blocks(orig):
        data = bytearray(decompress(orig, src)[0])
        for k in range(23):
            if (t, k) in names:
                en = names[t, k][1]
                assert fits16(en), f"{t},{k} {en}: too wide"
                data[k * 160:(k + 1) * 160] = render16(en, outline=True)
        at = place(rom, orig, src, data, space)
        if at != src:
            for lo, hi, _ in sf5_names.LOADERS + ((0x3A3F1, 0x3A4C3, 0),):   # $87:A407 reloads blocks 0-13
                i = rom.find(orig[ldy:ldy + 6], lo, hi)
                if i >= 0:
                    repoint_ldy(rom, i, at)


def build(identity=False):
    check()
    orig = ORIG.read_bytes()
    rom = bytearray(orig)
    OUT.unlink(missing_ok=True)  # a failed build must not leave an old ROM to test
    if not identity:
        rom += b"\xff" * (SIZE - len(rom))
        space = Space(FREE)
        team_blocks(rom, orig, space)
        sheets, new = text.edits(orig)
        blocks = {src: [fn] for src, fn in sheets.items()}
        for part in (gfx.edits(orig), fa.edits(orig), trivia.edits(orig), stampfont.edits(orig), editor.edits(orig),
                     paper.edits(orig)):
            for src, fns in part.items():
                blocks.setdefault(src, []).extend(fns)
        for src, fns in blocks.items():
            relocate(rom, orig, src, lambda b, fns=fns: [f(b) for f in fns], space, gfx.LZ_EXTRA.get(src, ()))
        strings(rom, orig, new)
        fa.apply(rom, orig, space)
        trivia.apply(rom, orig, space)
        for at, data in {**gfx.ump_templates(orig), **text.header_x(orig), **gfx.card_strings(orig), **editor.raw(orig)}.items():
            rom[at:at + len(data)] = data
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(rom)
    return OUT


if __name__ == "__main__":
    print(build("--identity" in sys.argv))
