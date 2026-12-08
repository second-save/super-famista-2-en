import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "games/sf2"))
import namegrid  # noqa: E402
import text  # noqa: E402


def _words(b):
    return [b[i] | b[i + 1] << 8 for i in range(0, len(b), 2)]


def test_sf2_password_and_name_tables_round_trip():
    t = namegrid.tables()
    grid, namebyte, pwvalue = _words(t[namegrid.GRID]), t[namegrid.NAMEBYTE], t[namegrid.PWVALUE]
    pwcode, cmap = _words(t[namegrid.PWCODE]), _words(text.charmap())
    assert len(pwcode) == 162 and len(set(pwcode)) == 162
    for v, fc in enumerate(pwcode):  # every value the encoder shows can be typed back to the same value
        typed = [j for j in range(0x180) if grid[j] == fc]
        assert typed and all(pwvalue[j] == v for j in typed), v
    for j in range(0x180):  # a typed hero name stores bytes that the charmap shows as the typed glyphs
        if grid[j]:
            assert cmap[namebyte[j]] == grid[j], hex(j)
        else:
            assert pwvalue[j] == 0x80, hex(j)
