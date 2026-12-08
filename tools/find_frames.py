"""List shots whose crop has at least N pixels near a colour (find a short-lived overlay in a long run).
    /usr/local/bin/python3 tools/find_frames.py DIR x,y,w,h R,G,B [--tol 40] [--min 20]
"""
import argparse
from pathlib import Path

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument("dir")
ap.add_argument("rect")
ap.add_argument("rgb")
ap.add_argument("--tol", type=int, default=40)
ap.add_argument("--min", type=int, default=20)
a = ap.parse_args()
x, y, w, h = map(int, a.rect.split(","))
want = tuple(map(int, a.rgb.split(",")))
for p in sorted(Path(a.dir).glob("f*.png")):
    im = Image.open(p).convert("RGB").crop((x, y, x + w, y + h))
    n = sum(1 for c in im.getdata() if all(abs(c[i] - want[i]) <= a.tol for i in range(3)))
    if n >= a.min:
        print(p.name, n)
