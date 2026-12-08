"""Which LZ blocks (tools/lzcat.py --dump DIR) feed a VRAM dump? Summary per block, runs of >= MIN tiles.

    python3 tools/vramsrc.py VRAM.bin BLOCKDIR [--min 4]
"""
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from skill import SKILL  # noqa: E402

vram, blocks = sys.argv[1], sys.argv[2]
mn = int(sys.argv[sys.argv.index("--min") + 1]) if "--min" in sys.argv else 4
for fmt in ("snes4", "snes2", "snes8"):
    out = subprocess.run([sys.executable, str(Path(SKILL) / "scripts/vramfind.py"), vram, blocks, "--fmt", fmt],
                         capture_output=True, text=True).stdout
    agg = defaultdict(list)
    for line in out.splitlines():
        if not line.startswith("VRAM"):
            continue
        p = line.split()
        tiles = int(line.split("(")[1].split("tiles")[0])
        if tiles >= mn:
            agg[Path(p[5]).stem].append(f"{p[1]}<-{p[6]}({tiles})")
    for blk, runs in sorted(agg.items()):
        print(fmt, blk, " ".join(runs[:6]), "..." if len(runs) > 6 else "")
