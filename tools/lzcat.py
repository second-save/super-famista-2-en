"""Catalog LZ assets: every `LDA #bank / LDY #addr / LDX #dest / JSL decompressor` loader site
(SF1 $04:C5A3, SF2 $04:8E7C, picked by the title byte).

    python3 tools/lzcat.py ROM [--dump DIR]    # prints site, source, size; --dump writes DIR/<src>.bin
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from famlz import decompress  # noqa: E402

ENTRY = {b" ": b"\xa3\xc5\x04", b"2": b"\x7c\x8e\x04"}  # title byte $7FCB (" " SF1, "2" SF2) -> JSL target


def sites(rom):
    """[(file offset of LDA, source file offset, dest)] for every loader call."""
    out = []
    loader = re.compile(rb"\xa9(.)\xa0(..)\xa2(..)\x22" + re.escape(ENTRY[rom[0x7FCB:0x7FCC]]), re.S)
    for m in loader.finditer(rom):
        bank, addr, dest = m[1][0], int.from_bytes(m[2], "little"), int.from_bytes(m[3], "little")
        if addr < 0x8000:
            continue
        out.append((m.start(), (bank & 0x7F) << 15 | (addr & 0x7FFF), dest))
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
