"""Build the English Super Famista 1: python3 -X utf8 tools/build_sf1.py [--identity]  -> build/sf1_en.sfc

--identity writes the untouched ROM through the same path (expansion off) for the identity test.
Layout: bank $20 (file 0x100000) = name strips (40 bytes each, by player id); bank $21 (0x108000) = engine
(games/sf1/asm/names.s, assembled with ca65/ld65). Hooks are listed in HOOKS with the bytes they replace.
"""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from check_rom import check
from namefont import render, width, SLOT

ORIG = ROOT / "rom/Super Famista (Japan).sfc"
OUT = ROOT / "build/sf1_en.sfc"
ASM = ROOT / "games/sf1/asm"
NAMES = ROOT / "games/sf1/names.tsv"
REC_BASE, REC_SIZE, REC_COUNT = 0x8000, 32, 504
GFX, CODE = 0x100000, 0x108000

# (file offset, original bytes, new bytes, why)
HOOKS = [
    (0x0005C5, "c2207afa", "22008021", "NMI tail: REP #$20/PLY/PLX -> nmi_hook (uploads queued name strips last)"),
    (0x0161A7, "a905853ebd0000", "220480214ccde1", "$02:E1A7 lineup/pitcher name loop -> site_lineup; JMP $E1CD"),
    (0x01629E, "a905853ebd0000", "220c80214cc4e2", "$02:E29E batting-order name loop -> site_order; JMP $E2C4"),
    (0x025748, "18b9000069609d", "220880214c99d7", "$04:D748 in-game panel name copy -> site_panel; JMP $D799"),
]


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


def assemble():
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    subprocess.run(["ca65", "--cpu", "65816", "-o", build / "names.o", "-l", build / "names.lst", ASM / "names.s"],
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
        code = assemble()
        assert len(code) < 0x8000
        rom[CODE:CODE + len(code)] = code
        for off, old, new, why in HOOKS:
            old, new = bytes.fromhex(old), bytes.fromhex(new)
            assert rom[off:off + len(old)] == old, f"hook {off:#x} ({why}): original bytes differ"
            rom[off:off + len(new)] = new
    OUT.write_bytes(rom)
    return OUT


if __name__ == "__main__":
    print(build("--identity" in sys.argv))
