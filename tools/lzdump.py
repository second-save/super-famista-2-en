"""Decompress every source named in lzlog/lzcaller logs into DIR/<src>.bin (adds table-driven loads to lzcat's dump).
    python3 tools/lzdump.py ROM DIR LOG..."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from famlz import decompress  # noqa: E402

rom = Path(sys.argv[1]).read_bytes()
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
for log in sys.argv[3:]:
    for bank, addr in re.findall(r"src=([0-9A-F]{2}):([0-9A-F]{4})", Path(log).read_text()):
        src = (int(bank, 16) & 0x7F) << 15 | int(addr, 16) & 0x7FFF
        f = out / f"{src:06x}.bin"
        if not f.exists():
            try:
                f.write_bytes(decompress(rom, src)[0])
                print(f"{src:06x}")
            except (ValueError, IndexError):
                print(f"{src:06x}: not LZ", file=sys.stderr)
