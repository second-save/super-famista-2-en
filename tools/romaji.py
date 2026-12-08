"""Kana -> simplified Hepburn (no macrons: おお/おう -> o, うう -> u), capitalised. Used for player surnames.
    python3 -X utf8 tools/romaji.py かとう こばやかわ   -> Kato Kobayakawa
"""
import sys

BASE = {}
for row, cons in (("あいうえお", ""), ("かきくけこ", "k"), ("さしすせそ", "s"), ("たちつてと", "t"),
                  ("なにぬねの", "n"), ("はひふへほ", "h"), ("まみむめも", "m"), ("らりるれろ", "r"),
                  ("がぎぐげご", "g"), ("ざじずぜぞ", "z"), ("だぢづでど", "d"), ("ばびぶべぼ", "b"),
                  ("ぱぴぷぺぽ", "p")):
    for k, v in zip(row, "aiueo"):
        BASE[k] = cons + v
BASE.update({"し": "shi", "ち": "chi", "つ": "tsu", "ふ": "fu", "じ": "ji", "ぢ": "ji", "づ": "zu",
             "や": "ya", "ゆ": "yu", "よ": "yo", "わ": "wa", "を": "o", "ん": "n", "ゔ": "vu"})
SMALL = {"ゃ": "a", "ゅ": "u", "ょ": "o"}


def to_hira(s):
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def romaji(kana):
    s = to_hira(kana).replace("　", "").replace(" ", "")
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c == "っ":
            nxt = romaji_char(s, i + 1)[0] if i + 1 < len(s) else ""
            out.append("t" if nxt.startswith("ch") else nxt[:1])
            i += 1
            continue
        if c == "ー":
            i += 1
            continue
        r, n = romaji_char(s, i)
        if r == "n" and i + n < len(s) and s[i + n] in "あいうえおやゆよ":
            r = "n'"
        out.append(r)
        i += n
    text = "".join(out)
    for a, b in (("ou", "o"), ("oo", "o"), ("uu", "u")):
        text = text.replace(a, b)
    return text[:1].upper() + text[1:]


def romaji_char(s, i):
    c = s[i]
    r = BASE.get(c, c)
    if i + 1 < len(s) and s[i + 1] in SMALL:
        stem = r[:-1]
        if stem in ("sh", "ch", "j"):
            return stem + SMALL[s[i + 1]], 2
        return stem + "y" + SMALL[s[i + 1]], 2
    return r, 1


if __name__ == "__main__":
    print(" ".join(romaji(w) for w in sys.argv[1:]))
