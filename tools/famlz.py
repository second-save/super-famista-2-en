"""Super Famista 1 graphics LZ (decompressor at $04:C5A3; call: A = bank, Y = address, X = dest, DB = dest bank).

Stream: flag byte, read LSB first; the highest set bit is a stop bit (flag shifted to 0 = read the next flag byte).
A flag byte of 0 ends the stream. Bit 1 = one literal byte. Bit 0 = count byte (0 = 256), then offset byte o:
copy count bytes from dest_pos - 256 + o (a back distance of 256 - o, 1..256), byte by byte (overlap allowed).

    python3 tools/famlz.py ROM OFFSET OUT.bin     # decompress, prints the compressed size
"""
import sys


def decompress(data, pos=0):
    out = bytearray()
    start = pos
    while True:
        flags = data[pos]; pos += 1
        if flags == 0:
            return bytes(out), pos - start
        while True:
            bit = flags & 1
            flags >>= 1
            if flags == 0:
                break
            if bit:
                out.append(data[pos]); pos += 1
            else:
                n = data[pos] or 256
                src = len(out) - 256 + data[pos + 1]
                pos += 2
                if src < 0:
                    raise ValueError(f"back reference before start at stream {pos:x}")
                for _ in range(n):
                    out.append(out[src]); src += 1


def compress(data):
    """Greedy LZ for this format: up to 7 items per flag byte (bit 7 = stop bit), matches of 3..256 bytes."""
    out = bytearray()
    i, n = 0, len(data)
    while i < n:
        flags, items = 0, bytearray()
        k = 0
        while k < 7 and i < n:
            best_len, best_dist = 0, 0
            for dist in range(1, min(256, i) + 1):
                j = i - dist
                L = 0
                while L < 256 and i + L < n and data[j + L] == data[i + L]:
                    L += 1
                if L > best_len:
                    best_len, best_dist = L, dist
                    if L == 256:
                        break
            if best_len >= 3:
                items += bytes((best_len & 0xFF, 256 - best_dist))
                i += best_len
            else:
                flags |= 1 << k
                items.append(data[i]); i += 1
            k += 1
        flags |= 1 << k  # stop bit
        out.append(flags); out += items
    out.append(0)
    return bytes(out)


if __name__ == "__main__":
    if sys.argv[1] == "--selftest":
        import os
        for blob in (b"", b"abc", b"\x00" * 1000, os.urandom(500), b"abcabcabcabd" * 90):
            assert decompress(compress(blob))[0] == blob
        print("selftest ok")
    else:
        rom = open(sys.argv[1], "rb").read()
        dec, used = decompress(rom, int(sys.argv[2], 16))
        open(sys.argv[3], "wb").write(dec)
        print(f"{used:#x} bytes -> {len(dec):#x}")
