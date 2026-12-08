"""Build the English Super Famista 2: python3 -X utf8 tools/build_sf2.py [--identity]  -> build/sf2_en.sfc

--identity writes the untouched ROM through the same path (no expansion) for the identity test.
Layout (2 MB): banks $20-$22 (file 0x100000) = name images, 200 x 160 bytes per bank; bank $23 (0x118000) =
engine (games/sf2/asm/names.s, ca65/ld65). Hooks are listed in HOOKS with the bytes they replace.
"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_rom import check
from namefont import render16, fits16
from lzpatch import relocate, edit_block
sys.path.insert(0, str(ROOT / "games/sf2"))
import text
import namegrid
import gfx

ORIG = ROOT / "rom/Super Famista 2 (Japan).sfc"
OUT = ROOT / "build/sf2_en.sfc"
ASM = ROOT / "games/sf2/asm"
NAMES = ROOT / "games/sf2/names.tsv"
REC_BASE, REC_SIZE, REC_COUNT = 0x27E40, 32, 500
IMG, PER_BANK, CODE, FREE = 0x100000, 200, 0x118000, 0x120000  # FREE: relocated LZ blocks (bank $24 on)

# (file offset, original bytes, new bytes, why)
HOOKS = [
    (0x016D86, "b903013042", "5c008023ea", "$02:ED86 name bitmap fill: LDA $0103,y / BMI -> JML name_hook"),
    (0x015C57, "b938000a0a18", "220480238042", "$02:DC57 profile values -> JSL prof1; BRA $DC9F"),
    (0x015CE0, "b938000a0a18", "220880238042", "$02:DCE0 profile values (2nd view) -> JSL prof2; BRA $DD28"),
    (0x01ED2D, "bf3eed03990600", "220c8023eaeaea", "$03:ED2D profile cursor position -> JSL prof_cursor"),
    (0x013C0A, "a9050085", "22108023", "$02:BC0A draft list name loop -> JSL draft_name"),
    (0x013C0E, "3ebd", "8017", "$02:BC0E -> BRA $BC27 (the original loop is skipped)"),
    (0x013F05, "a9050085", "22148023", "$02:BF05 draft pick name loop -> JSL draft_name2"),
    (0x013F09, "3ebd", "8015", "$02:BF09 -> BRA $BF20"),
    (0x013D4B, "a9050085", "22188023", "$02:BD4B draft lottery panel name loop -> JSL draft_name3"),
    (0x013D4F, "3ebd", "8015", "$02:BD4F -> BRA $BD66"),
    (0x013D69, "28", "00", "$02:BD68 panel '[' -> blank"),
    (0x0140D7, "a9050085", "221c8023", "$02:C0D7 draft signed-player name loop -> JSL draft_name4"),
    (0x0140DB, "3eb7", "8014", "$02:C0DB -> BRA $C0F1"),
    (0x0140F4, "28", "00", "$02:C0F3 signed-player '[' -> blank"),
    (0x013DC1, "1d", "2f", "$02:BDC0 panel 投 -> '/'"),
    (0x013DDC, "f7", "00", "$02:BDDB panel 打 -> blank"),
    # draft list LIST_SHEET codes (8x8, ASCII placed): '[' + position (4 cells, the pitcher's number in cell 2) ->
    # right-aligned "[P2]" / " [C]" / "[1B]"; throws 投 bats 打 -> "L/R "; 左 右 両 -> L R S; 評価 -> Rank (gfx)
    (0x013C2E, "28", "00", "$02:BC2D list '[' -> blank (the table cells carry it)"),
    (0x013F25, "28", "00", "$02:BF24 pick '[' -> blank"),
    (0x013D12, "1d1f0029" "1e1f2900" "191c1f29" "1a1c1f29" "1b1c1f29" "5b5c1f29" "5d5f1f29" "f5f61f29" "5e5f1f29",
     "2850" "0029" "00284329" "28314229" "28324229" "28334229" "28535329" "284c4629" "28434629" "28524629",
     "$02:BD12 positions P C 1B 2B 3B SS LF CF RF"),
    (0x013D36, "5d5ecf", "4c5253", "$02:BD36 hands 左 右 両 -> L R S"),
    (0x013C95, "1d", "2f", "$02:BC94 list 投 -> '/'"),
    (0x013F8C, "1d", "2f", "$02:BF8B pick 投 -> '/'"),
    (0x013CB8, "f7", "00", "$02:BCB7 list 打 -> blank"),
    (0x013FAF, "f7", "00", "$02:BFAE pick 打 -> blank"),
    (0x007D00, "ff" * 36, "0400" + "fffff0ff22000000" "ffff1f0022400000" "0200f0ff22800000" "02001f0022c00000",
     "$00:FD00 (free): wide profile cursor, $00:C7A6 with x -16 / +31"),
]


def names():
    rows = {}
    for line in NAMES.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        idx, jp, en, *_ = line.split("\t")
        rows[int(idx)] = en
    return rows


TEAM_TABLE = 0x0068D5  # $00:E8D5: 4 bytes per team byte (addr, bank, 0): LZ block of its 18 kanji name images


def team_blocks(rom, orig, en, cursor):
    """The kanji image blocks (also DMA'd whole by screens such as the hero's replace list) -> English images."""
    from famlz import compress, decompress
    teams = {}
    for i in range(REC_COUNT):
        b = orig[REC_BASE + i * REC_SIZE:REC_BASE + (i + 1) * REC_SIZE]
        if b[2:4] == b"\xff\xff" and b[:4] != b"\xff" * 4:
            teams.setdefault(b[0x0C], {})[b[0]] = en[i]
    for t, slots in sorted(teams.items()):
        e = TEAM_TABLE + 4 * t
        src = (orig[e + 2] & 0x7F) << 15 | (orig[e] | orig[e + 1] << 8) & 0x7FFF
        data = bytearray(decompress(orig, src)[0])
        assert len(data) == 18 * 160 and sorted(slots) == list(range(18)), t
        for s, name in slots.items():
            data[s * 160:(s + 1) * 160] = render16(name)
        packed = compress(bytes(data))
        if (cursor & 0x7FFF) + len(packed) > 0x8000:
            cursor = (cursor | 0x7FFF) + 1
        rom[cursor:cursor + len(packed)] = packed
        rom[e:e + 3] = (0x8000 | cursor & 0x7FFF).to_bytes(2, "little") + bytes((cursor >> 15,))
        cursor += len(packed)
    return cursor


def assemble():
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    subprocess.run(["ca65", "--cpu", "65816", "-o", build / "sf2.o", "-l", build / "sf2.lst", ASM / "names.s"],
                   check=True)
    subprocess.run(["ld65", "-C", ASM / "bank23.cfg", "-o", build / "sf2.bin", build / "sf2.o"], check=True)
    return (build / "sf2.bin").read_bytes()


def build(identity=False):
    check()
    rom = bytearray(ORIG.read_bytes())
    OUT.unlink(missing_ok=True)  # a failed build must not leave an old ROM to test
    if not identity:
        rom += b"\xFF" * (0x200000 - len(rom))
        rom[0x7FD7] = 0x0B  # 2 MB
        en = names()
        for i in range(REC_COUNT):
            off = REC_BASE + i * REC_SIZE
            if rom[off:off + 4] == b"\xff" * 4:
                assert i not in en, f"{i}: blank record has a name"
                continue
            name = en[i]
            assert fits16(name), f"{i} {name}: too wide"
            bank, k = divmod(i, PER_BANK)
            at = IMG + bank * 0x8000 + k * 160
            rom[at:at + 160] = render16(name)
            rom[off + 2:off + 12] = bytes((k, 0xE0 | bank)) + bytes(8)
        orig = bytes(rom[:0x100000])
        cursor = relocate(rom, orig, text.FONT_BLOCK, edit_block(orig, text.FONT_BLOCK, text.font), FREE)
        cursor = relocate(rom, orig, text.FONT_BLOCK2,
                          edit_block(orig, text.FONT_BLOCK2, lambda b: text.font(b, 0x100)), cursor)
        for off, new in text.edits(orig):
            rom[off:off + len(new)] = new
        tiles, defs, tables = namegrid.plan(orig)
        grid = namegrid.tile_edit(tiles)
        cursor = relocate(rom, orig, namegrid.TILES,
                          edit_block(orig, namegrid.TILES, lambda b: (grid(b), gfx.profile_labels(b))), cursor)
        for off, entry in defs.items():
            rom[off:off + 2] = entry.to_bytes(2, "little")
        for off, data in tables.items():
            rom[off:off + len(data)] = data
        cursor = team_blocks(rom, ORIG.read_bytes(), en, cursor)  # orig above already has the tagged records
        lz_edits, raw_edits = gfx.edits(orig)
        for src, fn in lz_edits.items():
            fn, ptrs = fn if isinstance(fn, tuple) else (fn, ())   # (edit, table pointers to repoint)
            cursor = relocate(rom, orig, src, edit_block(orig, src, fn), cursor, ptrs)
        import paper
        assert cursor <= paper.DATA, f"relocated LZ blocks ({cursor:#x}) reach the paper data bank"
        for off, data in raw_edits.items():
            rom[off:off + len(data)] = data
        code = assemble()
        assert len(code) < 0x8000
        rom[CODE:CODE + len(code)] = code
        for off, old, new, why in HOOKS:
            old, new = bytes.fromhex(old), bytes.fromhex(new)
            assert rom[off:off + len(old)] == old, f"hook {off:#x} ({why}): original bytes differ"
            rom[off:off + len(new)] = new
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(rom)
    return OUT


if __name__ == "__main__":
    print(build("--identity" in sys.argv))
