"""SF5 strings of the `$87:CDD1` byte-string engine (SF4's `$87:BAC0`: length byte, tile bytes | $EE), redrawn in
English with SF4's character-cell method (games/sf4/text.py): letters of a sheet share pool tiles taken from the
Japanese strings, strings rewritten in place, centred. Found with `STR=1 tools/debug/sf5_scene.sh` + strsheet4.py.
edits(orig) -> ({sheet src: edit fn}, {file offset: new string bytes}) for tools/build_sf5.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "sf3"))
from sf2mod import load

sf4text = load("text", "sf4")

# (sheet LZ src, fill, shadow, [(top string, bottom string, English)])
HEADERS = [
    (0x1393ED, 1, 3, [                               # BG3 tiles $100+ (pitcher select / batting order)
        (0x0438F8, 0x04390F, "PITCHER SELECT"),     # 先発投手を選んで下さい (1P)
        (0x043926, 0x043939, "BATTING ORDER"),      # 打順を決めて下さい
        (0x044428, 0x04443F, "PITCHER SELECT"),     # (2nd side)
        (0x044456, 0x044469, "BATTING ORDER"),
    ]),
]


def edits(orig):
    return sf4text.edits(orig, HEADERS)
