"""Random-press route for emu.py --route-str: python3 tools/monkey.py FRAMES [SEED] [BUTTONS]
Finds screens a scripted route doesn't reach (with tools/lua/strlog4.lua: which string sites run)."""
import random
import sys

frames, seed = int(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 1
buttons = (sys.argv[3] if len(sys.argv) > 3 else "a,b,start,select,up,down,left,right,x,y,l,r").split(",")
rng = random.Random(seed)
out, n = [], 0
while n < frames:
    wait = rng.choice((10, 20, 40, 80, 160))
    out += [f"6 {rng.choice(buttons)}", f"{wait} -"]
    n += 6 + wait
print(";".join(out))
