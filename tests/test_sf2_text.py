import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "games/sf2"))
import text  # noqa: E402


def test_sf2_text_fits():
    bad = []
    for k, q, *answers in text._rows(text.HERE / "questions.tsv", 5):
        try:
            text.wrap(q, [text.Q_FIRST, text.Q_CELLS, text.Q_CELLS])
        except AssertionError:
            bad.append(f"Q{k}: {q}")
        bad += [f"A{k}: {a} ({len(a)})" for a in answers if len(a) > text.A_CELLS]
    for slot, cells, en in text._rows(text.HERE / "strings.tsv", 3):
        if len(en) > int(cells):
            bad.append(f"S{slot}: {en} ({len(en)} > {cells})")
    assert not bad, "\n" + "\n".join(bad)


if __name__ == "__main__":
    test_sf2_text_fits()
