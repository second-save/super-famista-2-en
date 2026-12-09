"""Catalog LZ assets: every `LDA #bank / LDY #addr / LDX #dest / JSL decompressor` loader site
(SF1 $04:C5A3, SF2 $04:8E7C, picked by the title byte).

    python3 tools/lzcat.py ROM [--dump DIR]    # prints site, source, size; --dump writes DIR/<src>.bin
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from famlz import decompress  # noqa: E402

ENTRY = {b" ": b"\xa3\xc5\x04", b"2": b"\x7c\x8e\x04", b"T": b"\x4f\x80\x81"}  # title byte $7FCB -> JSL target
# SF3 (title "SUPER FAMISTA 3") loads with 16-bit A: LDA #$00bb, LDY #addr in either order, then LDX #dest.


def sf45(rom):
    """SF4 (title byte $7FCA '4') or SF5 ($7FCC '5'): decompressor $87:804F."""
    return rom[0x7FCA] == 0x34 or rom[0x7FCC] == 0x35


def sites(rom):
    """[(file offset of LDA, source file offset, dest)] for every loader call. SF3: (offset of the bank byte - 1,
    ...): `rom[site + 1]` is always the bank byte, `rom[site + 3:site + 5]` the address only in the LDA-first form,
    so SF3 callers that repoint use `sites3`."""
    if rom[0x7FCB:0x7FCC] == b"T" or sf45(rom):
        return [(lda, src, dest) for lda, _ldy, src, dest in sites3(rom)]
    out = []
    loader = re.compile(rb"\xa9(.)\xa0(..)\xa2(..)\x22" + re.escape(ENTRY[rom[0x7FCB:0x7FCC]]), re.S)
    for m in loader.finditer(rom):
        bank, addr, dest = m[1][0], int.from_bytes(m[2], "little"), int.from_bytes(m[3], "little")
        if addr < 0x8000:
            continue
        out.append((m.start(), (bank & 0x7F) << 15 | (addr & 0x7FFF), dest))
    return out


def sites3(rom):
    """SF3/SF4: [(offset of LDA #$00bb, offset of LDY #addr, source, dest)] for `LDA/LDY (any order), LDX, JSL`."""
    jsl = re.escape(b"\x22" + (b"\x4f\x80\x87" if sf45(rom) else ENTRY[b"T"]))   # SF4/SF5: $87:804F
    if rom[0x7FCA] == 0x34:   # SF4 bank $83 also calls it through `JSR $97E0` (PHB, DB=$7F, JSL, PLB)
        jsl = b"(?:" + jsl + rb"|\x20\xe0\x97)"
    out = []
    for pat, lda_first in ((rb"\xa9(.)\x00\xa0(..)\xa2(..)" + jsl, True), (rb"\xa0(..)\xa9(.)\x00\xa2(..)" + jsl, False)):
        for m in re.finditer(pat, rom, re.S):
            bank, addr = (m[1][0], m[2]) if lda_first else (m[2][0], m[1])
            addr = int.from_bytes(addr, "little")
            if addr < 0x8000 or rom[m.end() - 3] == 0x20 and m.start() >> 15 != 3:
                continue
            lda, ldy = (m.start(), m.start() + 3) if lda_first else (m.start() + 3, m.start())
            out.append((lda, ldy, (bank & 0x7F) << 15 | (addr & 0x7FFF), int.from_bytes(m[3], "little")))
    return sorted(out)


def sites4b(rom):
    """SF4 resumable LZ `$83:A6EB` (one slice per frame): [(offset of the address operand, offset of the bank operand,
    source)] for `LDA #addr / STA $0050 / STZ $0052 / LDA #$00bb / STA $0054`."""
    out = []
    for m in re.finditer(rb"\xa9(..)\x8d\x50\x00\x9c\x52\x00\xa9(.)\x00\x8d\x54\x00", rom, re.S):
        addr, bank = int.from_bytes(m[1], "little"), m[2][0]
        out.append((m.start() + 1, m.start() + 11, (bank & 0x7F) << 15 | addr & 0x7FFF))
    return out


if __name__ == "__main__":
    rom = Path(sys.argv[1]).read_bytes()
    dump = Path(sys.argv[sys.argv.index("--dump") + 1]) if "--dump" in sys.argv else None
    if dump:
        dump.mkdir(parents=True, exist_ok=True)
    seen = {}
    for site, src, dest in sites(rom):
        if src not in seen:
            data, n = decompress(rom, src)
            seen[src] = (len(data), n)
            if dump:
                (dump / f"{src:06x}.bin").write_bytes(data)
        print(f"site {site:#08x}  src {src:#08x}  dest ${dest:04X}  out {seen[src][0]:#06x}  packed {seen[src][1]:#06x}")
    print(f"{len(seen)} distinct blocks", file=sys.stderr)
