"""Build the English Super Famista 3: python3 -X utf8 tools/build_sf3.py [--identity]  -> build/sf3_en.sfc

--identity writes the untouched ROM through the same path (no expansion) for the identity test.
Layout (2 MB): file 0x100000 on = relocated LZ blocks (cursor runs up from FREE). Recon: docs/re/sf3.md.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_rom import check
from famlz import compress, decompress
from namefont import render16, fits16
import sf3_names
sys.path.insert(0, str(ROOT / "games/sf3"))
import editfont
import gfx
from lzcat import sites3

ORIG = ROOT / "rom/Super Famista 3 (Japan).sfc"
OUT = ROOT / "build/sf3_en.sfc"
FREE = 0x100000


def put(rom, cursor, packed):
    """Write an LZ block at cursor, never across a bank; returns (its file offset, the next cursor)."""
    if (cursor & 0x7FFF) + len(packed) > 0x8000:
        cursor = (cursor | 0x7FFF) + 1
    rom[cursor:cursor + len(packed)] = packed
    return cursor, cursor + len(packed)


def pointer(rom, at, off):
    """3-byte LoROM pointer (addr, bank | $80) at file offset `at`."""
    rom[at:at + 3] = (0x8000 | off & 0x7FFF).to_bytes(2, "little") + bytes((0x80 | off >> 15,))


def team_blocks(rom, orig, cursor):
    """Kanji teams 0-12: the 18 name images of each team, redrawn in English."""
    names = sf3_names.read_tsv()
    for t in range(sf3_names.KANJI_TEAMS):
        data = bytearray(18 * 160)
        for k in range(18):
            en = names[t, k][1]
            assert fits16(en), f"{t},{k} {en}: too wide"
            data[k * 160:(k + 1) * 160] = render16(en)
        packed = compress(bytes(data))
        assert decompress(packed)[0] == bytes(data)
        at, cursor = put(rom, cursor, packed)
        pointer(rom, sf3_names.TEAM_TABLE + 4 * t, at)
        for table in (0x01B411, 0x03291C):   # 3-byte copies ($03:B411, $06:A91C): post-game newspaper loads
            assert orig[table + 3 * t:table + 3 * t + 3] == orig[sf3_names.TEAM_TABLE + 4 * t:][:3]
            pointer(rom, table + 3 * t, at)
    return cursor


def relocate(rom, orig, src, fn, cursor, descs=()):
    """Edit LZ block src with fn, write it at cursor and repoint every `$01:804F` immediate loader (lzcat.sites3) and
    every `$03:A7ED` descriptor in descs (file offsets; +3 address, +5 bank)."""
    data = bytearray(decompress(orig, src)[0])
    fn(data)
    packed = compress(bytes(data))
    assert decompress(packed)[0] == bytes(data)
    at, cursor = put(rom, cursor, packed)
    loaders = [(lda, ldy) for lda, ldy, s, _ in sites3(orig) if s == src]
    assert loaders or descs, f"no loader for {src:#x}"
    for lda, ldy in loaders:
        rom[lda + 1] = 0x80 | at >> 15
        rom[ldy + 1:ldy + 3] = (0x8000 | at & 0x7FFF).to_bytes(2, "little")
    for d in descs:
        assert lorom_off(orig[d + 3] | orig[d + 4] << 8 | orig[d + 5] << 16) == src, f"descriptor {d:#x} is not {src:#x}"
        pointer(rom, d + 3, at)
    return cursor


def lorom_off(addr):
    return (addr >> 16 & 0x7F) << 15 | addr & 0x7FFF


def edit_font(rom, orig):
    """Edit teams and scouting pool: English font over the kana codes, records re-coded (games/sf3/editfont.py).
    The block is loaded from a dozen places (tables and immediates), so it stays where it is: it must not grow."""
    data = bytearray(decompress(orig, editfont.FONT_BLOCK)[0])
    old = decompress(orig, editfont.FONT_BLOCK)[1]
    editfont.font(data)
    packed = compress(bytes(data))
    assert decompress(packed)[0] == bytes(data)
    assert len(packed) <= old, f"edit font block grew: {len(packed)} > {old}"
    rom[editfont.FONT_BLOCK:editfont.FONT_BLOCK + len(packed)] = packed
    for off, codes in editfont.names().items():
        assert any(orig[off + 3:off + 8]), f"{off:#x}: not a named record"
        rom[off + 3:off + 8] = codes


def build(identity=False):
    check()
    orig = ORIG.read_bytes()
    rom = bytearray(orig)
    OUT.unlink(missing_ok=True)  # a failed build must not leave an old ROM to test
    if not identity:
        rom += b"\xFF" * (0x200000 - len(rom))
        rom[0x7FD7] = 0x0B  # 2 MB
        cursor = team_blocks(rom, orig, FREE)
        edit_font(rom, orig)
        lz, raw = gfx.edits(orig)
        for src, fn in lz.items():
            cursor = relocate(rom, orig, src, fn, cursor, gfx.DESCRIPTORS.get(src, ()))
        for data, ptrs in gfx.BLOBS:
            at, cursor = put(rom, cursor, data)
            for p in ptrs:
                pointer(rom, p, at)
        for off, data in raw.items():
            assert len(data) == len(orig[off:off + len(data)])   # in place: metatile edits must not grow raw defs
            rom[off:off + len(data)] = data
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(rom)
    return OUT


if __name__ == "__main__":
    print(build("--identity" in sys.argv))
