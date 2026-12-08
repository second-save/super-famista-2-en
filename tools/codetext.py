"""Find code-built BG3 text in SF1: runs of `LDA #tile` + `STA $Cxxx[,x|,y]` (buffer $7E:C000-$CFFF) whose tiles are
kana/kanji ($61-$DF, or $00-$1F stat kanji). Prints each run with its file offset and the decoded text.
    python3 -X utf8 tools/codetext.py ROM
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sf1_roster import GLYPHS

rom = Path(sys.argv[1]).read_bytes()


def glyph(t):
    if 0x60 <= t < 0x60 + len(GLYPHS):
        return GLYPHS[t - 0x60]
    if 0x20 <= t < 0x60:
        return chr(t)
    return f"[{t:02x}]"


runs, cur = [], []
i = 0
while i < len(rom) - 5:
    if rom[i] == 0xA9 and rom[i + 2] in (0x8D, 0x9D, 0x99) and 0xC0 <= rom[i + 4] <= 0xCF:
        cur.append((i, rom[i + 1], rom[i + 3] | rom[i + 4] << 8))
        i += 5
        continue
    if cur and i - (cur[-1][0] + 5) > 12:
        runs.append(cur)
        cur = []
    i += 1
for run in runs:
    tiles = [t for _, t, _ in run]
    if any(0x61 <= t <= 0xDF for t in tiles):
        print(f"{run[0][0]:06x}  {len(run):2} stores  " + "".join(glyph(t) for t in tiles)
              + "   " + " ".join(f"{a:04x}" for _, _, a in run))
