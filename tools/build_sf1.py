"""Build the English Super Famista 1: python3 -X utf8 tools/build_sf1.py [--identity]  -> build/sf1_en.sfc

--identity writes the untouched ROM through the same path (expansion off) for the identity test.
Layout: bank $20 (file 0x100000) = name strips (40 bytes each, by player id); bank $21 (0x108000) = engine
(games/sf1/asm/names.s, assembled with ca65/ld65). Hooks are listed in HOOKS with the bytes they replace.
"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "games/sf1"))
from check_rom import check
from famlz import compress, decompress
from lzcat import sites as lz_sites
from namefont import render, width, SLOT
import gfx
import paper

ORIG = ROOT / "rom/Super Famista (Japan).sfc"
OUT = ROOT / "build/sf1_en.sfc"
ASM = ROOT / "games/sf1/asm"
NAMES = ROOT / "games/sf1/names.tsv"
REC_BASE, REC_SIZE, REC_COUNT = 0x8000, 32, 504
GFX, CODE = 0x100000, 0x108000

# (file offset, original bytes, new bytes, why)
HOOKS = [
    (0x0005C5, "c2207afa", "22008021", "NMI tail: REP #$20/PLY/PLX -> nmi_hook (uploads queued name strips last)"),
    (0x023EAE, "22a3c504", "5c108021", "font loader: JSL decompress -> JML fontfix (keeps live name strips)"),
    (0x0245A3, "64606461", "5c148021", "LZ decompress entry -> lzhook (self-heal off until redrawn)"),
    (0x0179FD, "a21d20", "a22f20", "draft lottery header: 投 -> '/'"),
    (0x017A18, "a2f720", "a22020", "draft lottery header: 打 -> blank"),
    (0x0178E1, "a91d", "a92f", "draft list: 投 between throws and bats hands -> '/' (R/L)"),
    (0x017904, "a9f7", "a920", "draft list: 打 after the bats hand -> blank"),
    (0x017D02, "a905853eb76018", "220c80214c26fd", "$02:FD02 ROM-roster name loop -> site_rom; JMP $FD26"),
    (0x025748, "18b9000069609d", "220880214c99d7", "$04:D748 in-game panel name copy -> site_panel; JMP $D799"),
    # inning label "NN回オモテ/ウラ" ($04:D481) -> "TOP 1" / "BOT12": letters in $C382-6, tens $C388 (blank when 0)
    (0x025487, "8d82c3", "8d88c3", "inning tens digit -> $C388"),
    (0x02548E, "8d84c3", "8d8ac3", "inning ones digit -> $C38A"),
    (0x025491, "a9ca8d86c3", "a9208d8cc3", "回 -> blank at $C38C"),
    (0x02549B, "a9988d88c3a9b68d8ac3a9a68d8cc3", "a9548d82c3a94f8d84c3a9508d86c3", "オモテ -> TOP"),
    (0x0257BD, "a920", "a9c5", "pitcher ERA: blank before 防 -> tile $C5 (ERA left)"),
    (0x0257C2, "a9cb", "a9c6", "pitcher ERA: 防 -> tile $C6 (ERA right)"),
    (0x0254AC, "a9968d88c3a9ba8d8ac3a9938d8cc3", "a9428d82c3a94f8d84c3a9548d86c3", "ウラ -> BOT"),
    # post-game newspaper (bank $05, games/sf1/paper.py)
    (0x02C223, "a905853ebd", "2218802160", "$05:C223 name cells -> JSL m7_name / RTS"),
    (0x02C269, "a90a8560c2", "221c802160", "$05:C269 text line -> JSL m7_line / RTS"),
    (0x02C1F1, "a20000a00000", "22208021eaea", "$05:C1F1 page build start -> JSL m7_reset"),
    (0x02AFB5, "20c6b060", "5c248021", "$05:AFB5 page frame: JSR $B0C6 / RTS -> JML m7_frame (ends JML $05B0C6)"),
    (0x02BF12, "a01e0bbf31c405", "222880214c3dbf", "$05:BF12 manager name -> JSL m7_mgr / JMP $BF3D"),
    (0x018219, "865ee220", "5c2c8021", "$03:8219 sprite engine end -> JML m7_engine (puts the page's name sprites back)"),
    (0x02B852, "a900c08d2200", "22308021eaea", "$05:B852 headline DMA source -> JSL m7_banner (one 22-tile image by result)"),
    (0x02B858, "a98003", "a98005", "$05:B858 headline DMA size $380 -> $580 (tiles $EA-$FF)"),
    (0x02B86A, "c220a5", "4ca6b8", "$05:B86A headline word 1 DMA -> skip (JMP $B8A6)"),
    (0x02B8AD, "c220a5", "4cd1b8", "$05:B8AD headline word 2 DMA -> skip (JMP $B8D1)"),
]


def cells(*rows, width=8):
    """ASCII rows -> BG3 tile bytes (in-game font: tile = ASCII code for space, digits, A-Z), each padded to width."""
    out = b""
    for r in rows:
        assert len(r) <= width and all(c == " " or c.isdigit() or "A" <= c <= "Z" or c in "-.!?'" for c in r), r
        out += r.ljust(width).encode("ascii")
    return out


# (file offset, original length, new bytes, why): fixed-size tile tables rewritten in place
def menu_cells(s):
    """Menu-font text: ASCII, but '[' ']' sit at $28/$29 (the kanji 遊撃左右翼 took $5B-$5F)."""
    return s.encode("ascii").replace(b"[", b"\x28").replace(b"]", b"\x29")


TABLES = [
    (0x1795F, 36, b"".join(menu_cells(p.ljust(4)) for p in ("P]", "C]", "1B]", "2B]", "3B]", "SS]", "LF]", "CF]",
                                                             "RF]")),
     "$02:F95F draft list positions after '[': 投手] 捕手] 一塁手] ... (4 cells each)"),
    (0x17983, 3, b"LRS", "$02:F983 draft list throws/bats hand: 左 右 両"),
    (0x2657E, 48, cells("", "CANCEL", "RELIEF", "PITCHER", "CHANGE", "FIELDER"),
     "$04:E57E substitution menu, fielding: CANCEL / リリーフ / しゅびこうたい (2 rows per item)"),
    (0x265AE, 48, cells("", "CANCEL", "PINCH", "HITTER", "PINCH", "RUNNER"),
     "$04:E5AE substitution menu, batting: CANCEL / だいだ / だいそう"),
]


FONT_OLD = 0x0BE822  # BG3 font LZ block ($17:E822)
FREE = 0x110000      # edited LZ blocks go here (bank $22 on), never across a bank boundary


def relocate(rom, orig, src, packed, cursor):
    """Write a recompressed block at cursor and repoint every `LDA #bank / LDY #addr` loader of src."""
    if (cursor & 0x7FFF) + len(packed) > 0x8000:
        cursor = (cursor | 0x7FFF) + 1
    assert cursor + len(packed) <= len(rom), "out of expanded ROM"
    rom[cursor:cursor + len(packed)] = packed
    loaders = [site for site, s, _ in lz_sites(orig) if s == src]
    assert loaders, f"no loader for {src:#x}"
    for site in loaders:
        rom[site + 1] = cursor >> 15
        rom[site + 3:site + 5] = (0x8000 | cursor & 0x7FFF).to_bytes(2, "little")
    return cursor + len(packed)


def edit_block(orig, src, fn):
    data = bytearray(decompress(orig, src)[0])
    fn(data)
    out = compress(bytes(data))
    assert decompress(out)[0] == bytes(data)
    return out


def edit_font(rom):
    """BG3 font (tile n at n*16, 2bpp): kanji labels -> English, recompressed for bank $22."""
    from famlz import compress, decompress
    f = bytearray(decompress(rom, FONT_OLD)[0])

    def tile(n, data16):
        f[n * 16:n * 16 + 16] = data16

    def text_tile(n, s, x0=0):
        lo = render(s, x0)[0:16:2] if len(s) else bytes(8)  # first tile's 8 rows, bitplane 0
        tile(n, bytes(b for r in lo for b in (r, 0)))

    for n, ch in ((0xD5, "L"), (0xD6, "R"), (0xD7, "S")):  # 左 右 両: bats/throws
        tile(n, f[ord(ch) * 16:ord(ch) * 16 + 16])
    text_tile(0xCC, "HR")                                  # 本 (home runs)
    era = render("ERA", 1)                                 # 防 before the ERA -> 2 tiles $C5/$C6
    tile(0xC5, bytes(b for r in era[0:16:2] for b in (r, 0)))
    tile(0xC6, bytes(b for r in era[16:32:2] for b in (r, 0)))
    tile(0xEB, bytes(16))                                  # 票 after all-star vote counts (header says Fan Vote)
    rank = render("Rank")                                  # 評価 (draft list rating) -> $F8/$F9
    tile(0xF8, bytes(b for r in rank[0:16:2] for b in (r, 0)))
    tile(0xF9, bytes(b for r in rank[16:32:2] for b in (r, 0)))
    out = compress(bytes(f))
    assert decompress(out)[0] == bytes(f)
    return out


def lo_rom(off):
    return 0x800000 | ((off << 1) & 0x7F0000) | 0x8000 | (off & 0x7FFF)


def names():
    rows = {}
    for line in NAMES.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        idx, jp, en, *_ = line.split("\t")
        rows[int(idx)] = en
    assert sorted(rows) == list(range(REC_COUNT)), "names.tsv must list every record"
    return rows


LOOP_HEAD = bytes.fromhex("a905853ebd000018696099")  # LDA #5 / STA $3E / LDA $0000,x / CLC / ADC #$60 / STA abs,y
CHR_BY_BANK = {0x02: 0x2000, 0x04: 0x4000}  # BG3 chr base: bank $02 = menu screens, bank $04 = in-game
CHR_BY_SITE = {0x17996: 0x4000}  # draft lottery header: drawn on BG2 (mode 4, 2bpp, chr $4000)


def name_loops(rom):
    """Every 38-byte 5-cell name loop: (file offset, cpu address, bottom base, attr mode, attr value, counter zp).
    Most count in $3E; three all-star loops in bank $02 count in $60 and keep a pointer in $3E."""
    out = []
    for ctr in (0x3E, 0x60):
        head = LOOP_HEAD[:3] + bytes((ctr,)) + LOOP_HEAD[4:]
        i = rom.find(head)
        while i >= 0:
            b = rom[i:i + 38]
            bottom = b[11] | b[12] << 8
            top = b[20] | b[21] << 8
            assert b[10] == 0x99 and b[19] == 0x99 and top == bottom - 0x40, f"{i:#x}: unexpected loop"
            assert b[34:38] == bytes((0xC6, ctr, 0xD0, 0xDE)), f"{i:#x}: loop end"
            mode, val = {0xA5: (0, b[23]), 0xA9: (1, b[23])}[b[22]]
            out.append((i, lo_rom(i), bottom, mode, val, ctr))
            i = rom.find(head, i + 1)
    return out


def site_stub(cpu, ctr):
    """Bytes replacing a loop: JSL site_generic / JMP loop end. site_generic zeroes $3E (the usual counter), so
    a $60 loop saves $3E around the call and zeroes $60 itself. Returns (stub, JSL return address low word)."""
    end = (cpu + 38) & 0xFFFF
    jsl, jmp = bytes((0x22, 0x04, 0x80, 0x21)), bytes((0x4C, end & 0xFF, end >> 8))
    if ctr == 0x3E:
        return jsl + jmp, (cpu + 3) & 0xFFFF
    # PEI ($3E) / JSL / REP #$20 / PLA / STA $3E / SEP #$20 / STZ $60 / JMP
    return (bytes((0xD4, 0x3E)) + jsl + bytes((0xC2, 0x20, 0x68, 0x85, 0x3E, 0xE2, 0x20, 0x64, 0x60)) + jmp,
            (cpu + 5) & 0xFFFF)


def write_sites(loops):
    lines, keys = [], set()
    for off, cpu, bottom, mode, val, ctr in loops:
        key = site_stub(cpu, ctr)[1]
        assert key not in keys, f"site key clash {key:#x}"
        keys.add(key)
        chr_base = CHR_BY_SITE.get(off, CHR_BY_BANK[(cpu >> 16) & 0x7F])
        lines.append(f"        .word ${key:04X}, ${bottom:04X}, ${chr_base:04X}\n        .byte {mode}, ${val:02X}"
                     f"   ; file {off:#08x}\n")
    (ROOT / "build/sites.inc").write_text("".join(lines))


def assemble():
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    subprocess.run(["ca65", "--cpu", "65816", "-I", build, "-o", build / "names.o", "-l", build / "names.lst",
                    ASM / "names.s"],
                   check=True)
    subprocess.run(["ld65", "-C", ASM / "bank21.cfg", "-o", build / "names.bin", build / "names.o"], check=True)
    return (build / "names.bin").read_bytes()


def build(identity=False):
    check()
    rom = bytearray(ORIG.read_bytes())
    OUT.unlink(missing_ok=True)  # a failed build must not leave an old ROM to test
    if not identity:
        rom += b"\xFF" * (0x200000 - len(rom))
        rom[0x7FD7] = 0x0B  # 2 MB
        en = names()
        for i, name in en.items():
            assert width(name) <= SLOT, f"{i} {name}: {width(name)} px"
            strip = render(name)[0::2]  # bitplane 0 only
            rom[GFX + i * 40:GFX + i * 40 + 40] = strip
            off = REC_BASE + i * REC_SIZE
            rom[off:off + 10] = bytes((i & 0xFF, 0x80 | i >> 8)) + bytes(8)
        extra = list(paper.STADIUMS.values()) + paper.MANAGERS   # newspaper pseudo ids 504..
        for k, name in enumerate(extra):
            i = paper.STADIUM_ID + k
            assert width(name) <= SLOT, name
            rom[GFX + i * 40:GFX + i * 40 + 40] = render(name)[0::2]
        assert GFX + (paper.STADIUM_ID + len(extra)) * 40 <= CODE
        orig = bytes(rom[:len(ORIG.read_bytes())])
        cursor = relocate(rom, orig, FONT_OLD, edit_font(rom), FREE)
        for src, fn in gfx.EDITS + [(paper.PAPER_CHR, paper.paper_chr), (paper.HEAD_CHR, paper.headlines)]:
            cursor = relocate(rom, orig, src, edit_block(orig, src, fn), cursor)
        lines = paper.line_images(decompress(orig, paper.PAPER_CHR)[0])   # needs only the paper tile
        assert cursor <= paper.LINE_GFX and set(rom[paper.LINE_GFX:paper.LINE_GFX + len(lines)]) == {0xFF}
        rom[paper.LINE_GFX:paper.LINE_GFX + len(lines)] = lines
        (ROOT / "build").mkdir(exist_ok=True)
        (ROOT / "build/m7slots.inc").write_text(
            "".join(f"        .word ${o:04X}, ${t:02X}, {n}\n" for o, t, n in paper.SLOTS))
        loops = name_loops(rom)
        write_sites(loops)
        code = assemble()
        assert len(code) < 0x8000
        rom[CODE:CODE + len(code)] = code
        for fn in gfx.ROM_EDITS + [paper.template_edit]:
            for off, new in fn(orig):
                rom[off:off + len(new)] = new
        for off, size, new, why in TABLES:
            assert len(new) == size, why
            rom[off:off + size] = new
        for off, old, new, why in HOOKS:
            old, new = bytes.fromhex(old), bytes.fromhex(new)
            assert rom[off:off + len(old)] == old, f"hook {off:#x} ({why}): original bytes differ"
            rom[off:off + len(new)] = new
        for off, cpu, *_, ctr in loops:
            stub = site_stub(cpu, ctr)[0]
            rom[off:off + len(stub)] = stub
    OUT.write_bytes(rom)
    return OUT


if __name__ == "__main__":
    print(build("--identity" in sys.argv))
