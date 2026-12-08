"""SF3 text drawn as graphics: edits to decompressed LZ blocks (tools/gfxtext.py), applied by tools/build_sf3.py.

edits(orig) -> {source offset of an LZ block: edit function, or (function, descriptor offsets)}; the build
recompresses each edited block to expanded ROM and repoints its loaders: `$01:804F` immediates (lzcat.sites3) and
the descriptors of the resumable decompressor `$03:A7ED` (+3 address, +5 bank; logged by tools/lua/lzlog2.lua).
BG maps of menu-type screens come from the metatile expander `$03:A75A` (tools/lua/metalog3.lua): index lists in
raw ROM (8 metatiles per row), 4x4 defs in an LZ block; games/sf2/gfx.py Meta edits them.
Workflow per screen: ppudump -> tools/maprows.py (map) -> find the tiles in work/sf3/lz_blocks (tools/lzdump.py)
-> `tools/gfxtext.py preview` (colours).
"""
from famlz import decompress
from gfxtext import draw, erase
from sf2mod import load

Meta, span = load("gfx").Meta, load("gfx").span   # SF2's metatile map editor: same 4x4 format


def lorom(addr):
    return (addr >> 16 & 0x7F) << 15 | addr & 0x7FFF


# ---- main menu: BG1 tiles LZ $8D:C551 (desc $03:BC15, tile n at n*32), defs LZ $9D:AD63 (desc $03:BC6D) -> $7F:0200,
# index $1F:BD60 (8 x 8 metatiles). Header メニューを選んで下さい = tiles $01-$2A on rows 1-2, cols 5-26 (two blank
# cells in row 1): glyph 5, shadow 6, on 0. English: rows 1-2, cols 5-25 get tiles $01-$2A row-major.
MENU_TILES, MENU_DEFS, MENU_IDX = 0x06C551, 0x0EAD63, 0x0FBD60
MENU_DESC = {MENU_TILES: [0x1BC15], MENU_DEFS: [0x1BC6D]}


def header(meta, row, c0, c1, pool, clear=(4, 27)):
    """A 2-row header strip: cols clear on rows row, row+1 -> blank, then c0..c1 get tiles from pool row-major.
    Returns the rect's entries for draw()."""
    tiles = list(pool)
    assert len(tiles) >= 2 * (c1 - c0 + 1), "pool too small"
    for h in (0, 1):
        for c in range(clear[0], clear[1] + 1):
            meta.set(0, row + h, c, tiles.pop(0) if c0 <= c <= c1 else 0)
    return meta.rect(0, row, c0, row + 1, c1)


def menu(orig):
    meta = Meta(orig, (MENU_IDX,), bytearray(decompress(orig, MENU_DEFS)[0]))
    rect = header(meta, 1, 5, 25, span(0x01, 0x2A))

    def tiles(b):
        for t in span(0x01, 0x2A):
            erase(b, 0, [[t]], glyph=(5, 6), bg=0)
        draw(b, 0, rect, "MENU SELECT", fill=5, outline=6, shadow=True)

    def defs(b):
        b[:] = meta.defs
    return {MENU_TILES: tiles, MENU_DEFS: defs}


def edits(orig):
    out = {}
    for part in (menu,):
        for src, fn in part(orig).items():
            assert src not in out, f"{src:#x} edited twice"
            out[src] = fn
    return out


DESCRIPTORS = {**MENU_DESC}
