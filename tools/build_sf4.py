"""Build the English Super Famista 4: python3 -X utf8 tools/build_sf4.py [--identity]  -> build/sf4_en.sfc

The ROM is already 2 MB; edited LZ blocks go back in place when they fit, else into the free runs (FREE).
Recon: docs/re/sf4.md.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_rom import check
from famlz import compress, decompress
from namefont import fits16, render16
import sf4_names
from lzcat import sites3, sites4b
sys.path.insert(0, str(ROOT / "games/sf4"))
import text
import gfx
import kana

ORIG = ROOT / "rom/Super Famista 4 (Japan) (Rev 1).sfc"
OUT = ROOT / "build/sf4_en.sfc"
FREE = [(0x49220, 0x50000), (0x1A9A40, 0x1B0000), (0x1F6E90, 0x200000)]   # $FF/$00 runs in the original


class Space:
    """Free ROM runs; take(n) returns a file offset that does not cross a bank."""
    def __init__(self, runs):
        self.runs = [list(r) for r in runs]

    def take(self, n):
        for r in self.runs:
            at = r[0]
            if (at & 0x7FFF) + n > 0x8000:
                at = (at | 0x7FFF) + 1
            if at + n <= r[1]:
                r[0] = at + n
                return at
        raise SystemExit(f"out of free space for {n} bytes")


def place(rom, orig, src, data, space):
    """Compress data for the block at src: in place if it fits, else in free space. Returns its file offset."""
    packed = compress(bytes(data))
    assert decompress(packed)[0] == bytes(data)
    old = decompress(orig, src)[1]
    at = src if len(packed) <= old else space.take(len(packed))
    rom[at:at + len(packed)] = packed
    return at


def repoint_ldy(rom, ldy, at):
    """`LDY #addr / LDA #$00bb` loader at ldy: new address and bank."""
    assert rom[ldy] == 0xA0 and rom[ldy + 3] == 0xA9
    rom[ldy + 1:ldy + 3] = (0x8000 | at & 0x7FFF).to_bytes(2, "little")
    rom[ldy + 4] = 0x80 | at >> 15


def team_blocks(rom, orig, space):
    """Kanji teams: their 23 name images redrawn in English (outlined like the originals)."""
    names = sf4_names.read_tsv()
    for t, src, ldy in sf4_names.blocks(orig):
        data = bytearray(decompress(orig, src)[0])
        if len(data) != 23 * 160:
            continue   # block 14: not names
        for k in range(23):
            if (t, k) in names:
                en = names[t, k][1]
                assert fits16(en), f"{t},{k} {en}: too wide"
                data[k * 160:(k + 1) * 160] = render16(en, outline=True)
        at = place(rom, orig, src, data, space)
        if at != src:
            repoint_ldy(rom, ldy, at)


def relocate(rom, orig, src, fn, space):
    """Edit LZ block src with fn; in place if it still fits, else moved and every immediate loader repointed."""
    data = bytearray(decompress(orig, src)[0])
    fn(data)
    at = place(rom, orig, src, data, space)
    if at != src:
        loaders = [(lda, ldy) for lda, ldy, s, _ in sites3(orig) if s == src]
        slices = [(a, b) for a, b, s in sites4b(orig) if s == src]
        assert loaders or slices, f"no loader for {src:#x}"
        for lda, ldy in loaders:
            rom[lda + 1] = 0x80 | at >> 15
            rom[ldy + 1:ldy + 3] = (0x8000 | at & 0x7FFF).to_bytes(2, "little")
        for a, b in slices:
            rom[a:a + 2] = (0x8000 | at & 0x7FFF).to_bytes(2, "little")
            rom[b] = 0x80 | at >> 15


def strings(rom, orig, new):
    """Strings rewritten in place: a length byte + tile bytes, never longer than the original."""
    for off, data in new.items():
        assert data[0] <= orig[off], f"string {off:#x} grew: {data[0]} > {orig[off]}"
        rom[off:off + len(data)] = data


def build(identity=False):
    check()
    orig = ORIG.read_bytes()
    rom = bytearray(orig)
    OUT.unlink(missing_ok=True)  # a failed build must not leave an old ROM to test
    if not identity:
        space = Space(FREE)
        team_blocks(rom, orig, space)
        sheets, new = text.edits(orig)
        blocks = {src: [fn] for src, fn in sheets.items()}
        for src, fns in gfx.edits(orig).items():
            blocks.setdefault(src, []).extend(fns)
        for src, fns in blocks.items():
            relocate(rom, orig, src, lambda b, fns=fns: [f(b) for f in fns], space)
        strings(rom, orig, new)
        for at, data in {**gfx.stadium_records(), **kana.raw(orig), **gfx.tryout_code(orig),
                         **gfx.rookie_strings(orig), **gfx.ump_templates(orig), **text.header_x(orig)}.items():
            rom[at:at + len(data)] = data
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(rom)
    return OUT


if __name__ == "__main__":
    print(build("--identity" in sys.argv))
