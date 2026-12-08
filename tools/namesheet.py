"""Preview rendered names: python3 -X utf8 tools/namesheet.py OUT.png NAME [NAME ...]  (6x zoom, light on dark)."""
import sys
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
from namefont import render

out, names = sys.argv[1], sys.argv[2:]
img = Image.new("P", (40, len(names) * 9))
img.putpalette([20, 20, 40, 230, 230, 230] + [0] * 762)
for n, name in enumerate(names):
    b = render(name)
    for t in range(5):
        for y in range(8):
            for c in range(8):
                if b[t * 16 + y * 2] >> (7 - c) & 1:
                    img.putpixel((t * 8 + c, n * 9 + y), 1)
img.resize((240, len(names) * 54), Image.NEAREST).save(out)
