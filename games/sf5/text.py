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
        # substitution menu (START between pitches): SF4's strings 0x3C5 bytes earlier, TIGHT and HEADER_X as SF4
        (0x022A0A, 0x022A13, "COMMAND"),            # コマンド
        (0x022A1C, 0x022A2B, " - SELECT"),          # を選んで下さい
        (0x022A3A, 0x022A3F, "PH"),                 # 代打
        (0x022A44, 0x022A4D, "PR 1B"),              # 1塁代走
        (0x022A56, 0x022A5F, "PR 2B"),
        (0x022A68, 0x022A71, "PR 3B"),
        (0x022A7A, 0x022A83, "SWITCH"),             # スイッチ
        (0x022A8C, 0x022A91, "END"),                # 終了
        (0x022A96, 0x022A9F, "RELIEF"),             # リリーフ
        (0x022AA8, 0x022AB1, "FIELDERS"),           # 野手交代
        (0x022ABA, 0x022AC3, "POSITION"),           # 守備位置 (SF4 had 交代野手 here)
    ]),
    (0x14F876, 1, 3, [                               # BG3 sheet (editor: $EE = $2200; tiles $00-$77 only, the
        (0x251D7, 0x251DE, "BATTER"),               # league card uses $78+) 番打者 (after the slot digit)
        (0x251E5, 0x251EA, "PH"),                   # 代打
        (0x251EF, 0x251F4, "CL"),                   # 抑え (closer)
        (0x251F9, 0x251FE, "MGR"),                  # 監督
        (0x25203, 0x2520A, "ACTIVE"),               # 出場中
        (0x25211, 0x2521A, "INACTIVE"),             # 出場停止
        (0x25223, 0x2522E, "EDIT"),                 # エディット
        (0x25239, 0x25242, "IN/OUT"),               # 出場変更
        (0x2524B, 0x25250, "DEL"),                  # 消す
    ]),
]
TIGHT = set(range(0x022A0A, 0x022ACC)) | {0x251D7, 0x251DE}   # BATTER sits right after its digit
# Noun + suffix headers: (suffix LDX operand, its column, [(noun LDX operand, noun)]), as SF4's text.HEADER_X.
HEADER_X = [(0x22807, 15, [(0x227F3, "COMMAND"), (0x22851, "PR 1B"), (0x2286D, "PR 2B"), (0x22889, "PR 3B"),
                           (0x228A6, "RELIEF"), (0x228E0, "POSITION")]),
            (0x22836, 12, [(0x22822, "PH")])]


def edits(orig):
    return sf4text.edits(orig, HEADERS, tight=TIGHT)


def header_x(orig):
    sf4text.HEADER_X = HEADER_X
    return sf4text.header_x(orig)
