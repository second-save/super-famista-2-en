"""Title logos (SF1, SF2): a logo.bin image (tools/make_logo_sf*.py) -> 4bpp tiles + map words for the metatile maps.

logo.bin = 256x128 colour indices, 32x16 cell palettes (0 = empty cell), then the (R) cell (row, col).
"""


def load(path):
    d = path.read_bytes()
    return d[:256 * 128], d[256 * 128:256 * 128 + 512], tuple(d[-2:])


def tile(px, pal, keep, free):
    """Cells -> (tiles, {tile data: tile number}, {(row, col): map word}). keep = {(row, col): original word} for
    cells left as they were; new tiles take numbers from free, identical tiles shared."""
    tiles, index_of, words = [], {}, {}
    for r in range(16):
        for c in range(32):
            if (r, c) in keep:
                words[r, c] = keep[r, c]
                continue
            p = pal[r * 32 + c]
            if not p:
                words[r, c] = 0
                continue
            data = bytearray(32)
            for y in range(8):
                for x in range(8):
                    v = px[(r * 8 + y) * 256 + c * 8 + x]
                    for plane in range(4):
                        if v >> plane & 1:
                            data[(plane // 2) * 16 + y * 2 + (plane & 1)] |= 0x80 >> x
            data = bytes(data)
            if data not in index_of:
                index_of[data] = free[len(tiles)]
                tiles.append(data)
            words[r, c] = p << 10 | index_of[data]
    assert len(tiles) <= len(free), f"logo needs {len(tiles)} tiles, {len(free)} free"
    return tiles, index_of, words
