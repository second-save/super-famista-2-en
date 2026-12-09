"""Build helpers shared by SF4 and SF5 (same LZ decompressor $87:804F and loader shapes): free space, block
placement and loader repointing."""
from famlz import compress, decompress
from lzcat import sites3, sites4b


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


def relocate(rom, orig, src, fn, space, extra=()):
    """Edit LZ block src with fn; in place if it still fits, else moved and every immediate loader repointed.
    extra: more (bank operand, address operand) file offsets to repoint (table-driven loaders)."""
    data = bytearray(decompress(orig, src)[0])
    fn(data)
    at = place(rom, orig, src, data, space)
    if at != src:
        loaders = [(lda, ldy) for lda, ldy, s, _ in sites3(orig) if s == src]
        slices = [(a, b) for a, b, s in sites4b(orig) if s == src]
        assert loaders or slices or extra, f"no loader for {src:#x}"
        for lda, ldy in loaders:
            rom[lda + 1] = 0x80 | at >> 15
            rom[ldy + 1:ldy + 3] = (0x8000 | at & 0x7FFF).to_bytes(2, "little")
        for a, b in slices:
            rom[a:a + 2] = (0x8000 | at & 0x7FFF).to_bytes(2, "little")
            rom[b] = 0x80 | at >> 15
        for b, a in extra:
            rom[b] = 0x80 | at >> 15
            rom[a:a + 2] = (0x8000 | at & 0x7FFF).to_bytes(2, "little")
    return at


def strings(rom, orig, new):
    """Strings rewritten in place: a length byte + tile bytes, never longer than the original."""
    for off, data in new.items():
        assert data[0] <= orig[off], f"string {off:#x} grew: {data[0]} > {orig[off]}"
        rom[off:off + len(data)] = data
