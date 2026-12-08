"""Render the sprites of a SNES ppudump and list them (index, x, y, size, tile, palette).
    /usr/local/bin/python3 tools/render_oam.py DUMP_PREFIX OUT.png [--box x,y,w,h]
--box lists only sprites overlapping that screen rect. Reads .vram.bin .pal.bin .oam.bin .ppu.txt.
"""
import re
import sys

from PIL import Image

pre, out = sys.argv[1], sys.argv[2]
box = [int(v) for v in sys.argv[sys.argv.index("--box") + 1].split(",")] if "--box" in sys.argv else None
vram = open(pre + ".vram.bin", "rb").read()
pal = open(pre + ".pal.bin", "rb").read()
oam = open(pre + ".oam.bin", "rb").read()
ppu = dict(re.findall(r"ppu\.(\w+)=(\S+)", open(pre + ".ppu.txt").read()))
base, gap = int(ppu["oamBaseAddress"]), int(ppu["oamAddressOffset"])   # words
SIZES = [(8, 16), (8, 32), (8, 64), (16, 32), (16, 64), (32, 64), (16, 32), (16, 32)][int(ppu["oamMode"])]
col = [((c & 31) << 3, (c >> 5 & 31) << 3, (c >> 10 & 31) << 3)
       for c in (pal[i * 2] | pal[i * 2 + 1] << 8 for i in range(256))]


def px(tile, x, y):
    """4bpp pixel of OBJ tile (0-511) at x, y."""
    w = (base + tile * 16 + (gap if tile >= 256 else 0)) & 0x7FFF
    a = w * 2 + y * 2
    b0, b1, b2, b3 = vram[a], vram[a + 1], vram[a + 16], vram[a + 17]
    s = 7 - x
    return (b0 >> s & 1) | (b1 >> s & 1) << 1 | (b2 >> s & 1) << 2 | (b3 >> s & 1) << 3


im = Image.new("RGB", (256, 224), (255, 0, 255))
for i in reversed(range(128)):          # sprite 0 on top
    x, y, t, a = oam[i * 4:i * 4 + 4]
    hi = oam[512 + i // 4] >> (i % 4 * 2) & 3
    x |= (hi & 1) << 8
    if x >= 256:
        x -= 512
    size = SIZES[hi >> 1]
    tile, pal_i = t | (a & 1) << 8, (a >> 1) & 7
    hf, vf = a & 0x40, a & 0x80
    if y >= 224 and y + size <= 256:
        continue
    if box and not (x < box[0] + box[2] and x + size > box[0] and y < box[1] + box[3] and y + size > box[1]):
        continue
    print(f"{i:3d} x={x:4d} y={y:3d} {size}px tile={tile:03X} pal={pal_i} {'H' if hf else ''}{'V' if vf else ''}")
    for sy in range(size):
        for sx in range(size):
            tx, ty = (size - 1 - sx if hf else sx), (size - 1 - sy if vf else sy)
            # row/column wrap inside the 16x16-tile name table
            tl = (tile & 0x100) | (((tile >> 4) + ty // 8) & 0xF) << 4 | ((tile & 0xF) + tx // 8) & 0xF
            c = px(tl, tx % 8, ty % 8)
            X, Y = x + sx, (y + sy) & 0xFF
            if c and 0 <= X < 256 and Y < 224:
                im.putpixel((X, Y), col[128 + pal_i * 16 + c])
im.save(out)
