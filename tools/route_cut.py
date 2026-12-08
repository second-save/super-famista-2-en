"""Cut a route string ("N input;N input;...") after FRAMES frames, then append more steps: replays a savestate's
history from a cold boot (graphics edits need one).
    python3 tools/route_cut.py "ROUTE" FRAMES ["MORE"]
"""
import sys

route, frames = sys.argv[1], int(sys.argv[2])
out, t = [], 0
for step in route.split(";"):
    n, key = step.split(None, 1)
    n = int(n)
    if t + n >= frames:
        out.append(f"{frames - t} {key}")
        break
    out.append(step)
    t += n
if len(sys.argv) > 3:
    out.append(sys.argv[3])
print(";".join(s for s in out if not s.startswith("0 ")))
