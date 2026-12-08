"""Edit an LZ block and move it to expanded ROM, repointing every `LDA #bank / LDY #addr` loader (tools/lzcat.py)."""
from famlz import compress, decompress
from lzcat import sites as lz_sites


def relocate(rom, orig, src, packed, cursor, ptrs=()):
    """Write a recompressed block at cursor (never across a bank) and repoint every loader of src, plus ptrs: file
    offsets of 24-bit LoROM pointers (addr lo, addr hi, bank) to src in tables the loaders index."""
    if (cursor & 0x7FFF) + len(packed) > 0x8000:
        cursor = (cursor | 0x7FFF) + 1
    assert cursor + len(packed) <= len(rom), "out of expanded ROM"
    rom[cursor:cursor + len(packed)] = packed
    loaders = [site for site, s, _ in lz_sites(orig) if s == src]
    assert loaders or ptrs, f"no loader for {src:#x}"
    for site in loaders:
        rom[site + 1] = cursor >> 15
        rom[site + 3:site + 5] = (0x8000 | cursor & 0x7FFF).to_bytes(2, "little")
    for p in ptrs:
        old = int.from_bytes(orig[p:p + 2], "little") & 0x7FFF | (orig[p + 2] & 0x7F) << 15
        assert old == src, f"pointer {p:#x} -> {old:#x}, not {src:#x}"
        rom[p:p + 3] = bytes(((0x8000 | cursor) & 0xFF, (0x8000 | cursor & 0x7FFF) >> 8, cursor >> 15))
    return cursor + len(packed)


def edit_block(orig, src, fn):
    """Decompress src, run fn(bytearray) on it, return the recompressed block (round trip checked)."""
    data = bytearray(decompress(orig, src)[0])
    fn(data)
    out = compress(bytes(data))
    assert decompress(out)[0] == bytes(data)
    return out
