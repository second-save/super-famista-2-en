"""SF4 kana font (LZ 0x143F95, BG3 2bpp, 96 8x16 glyphs): code c = tiles 2c (top) / 2c+1; strings hold the byte 2c
(tile number, or tile - $100 / $200 when the font sits there).

The English build redraws the glyphs as Latin (ENGLISH): code c shows ENGLISH[c]. Kana strings are re-encoded
with encode()."""
KANA = ("あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよわんらりるれろ"   # 0-44
        "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ"                                     # 45-69
        "ぁぃぅぇぉゃゅょっー"                                                                   # 70-79
        " !?を")                                                                                # 80-83
assert len(KANA) == 84

# Latin glyphs over the codes. The name entry grid shows codes 0-44 (5 x 9, left) and 45-79 (5 x 7, right) row by
# row, so the order below lays out the grid. Codes 80+ keep their glyphs (space ! ? を, icons, ' . * ランダム).
ENGLISH = ("ABCDEFGHIJKLMNOPQRSTUVWXYZ.,'-&0123456789"   # 0-40
           "!?:/"                                          # 41-44
           "abcdefghijklmnopqrstuvwxyz()+#$%;<>")          # 45-79 (lowercase, extra signs)
assert len(ENGLISH) == 80, len(ENGLISH)


def decode(bs):
    return "".join(KANA[b // 2] if b // 2 < len(KANA) else f"[{b:02x}]" for b in bs)


def encode(text):
    """English text -> font bytes (2c); space = code 80."""
    return bytes(2 * (80 if ch == " " else ENGLISH.index(ch)) for ch in text)


def kana_bytes(text):
    return bytes(2 * KANA.index(ch) for ch in text)


FONT = 0x143F95

# Fixed kana strings, re-encoded in place: (offset, original kana, English) - English no longer than the original.
MANAGERS = 0x28C7D   # 16 x 5 bytes: 3-char name + 2 data bytes
MANAGER_EN = ["NAG", "TAK", "MIM", "HIG", "OGI", "SUZ", "NAK", "NOM", "KON", "OH ", "VAL", "UED", "MAS",
              "KAK", "KAK", "YUM"]   # ながし たかぎ みむら ひがし おおぎ すずき なかむ のむら こんど おう ばれん うえだ
#                                      まさや かくれ かくろ ゆめ
STADIUM_KANA = (0x25DD4, 0x25FD4)   # 12 x 8 bytes: 6-char name + 2 zero bytes (two copies)
STADIUM_EN = ["EGG DM", "JINGU", "MARINE", "TOKORO", "HARBOR", "SHACHI", "ROKKO", "U.ROKK", "DEER C", "SHAMOJ",
              "YUMMY", "NAMCO"]   # たまごどーむ じんぐうもり まりん ところざわ みなとのよこ しゃちほこ ろっこうさん
#                                   うらろっこう しかせんべい しゃもじ うまかどーむ なむこ
FIXED = [(0x25C71, "なし", "NO"), (0x25C74, "あり", "ON"), (0x25FC2, "なし", "NO"), (0x25FC5, "あり", "ON"),
         (0x2978E, "らいばる ", "RIVAL")]


def raw(orig):
    """{offset: bytes} for the fixed kana strings."""
    out = {}

    def put(off, kana_text, en, n):
        assert len(en) <= n, en
        if kana_text:
            assert orig[off:off + len(kana_text)] == bytes(80 * 2 if c == " " else 2 * KANA.index(c)
                                                           for c in kana_text), (hex(off), kana_text)
        out[off] = encode(en.ljust(n))
    for k, en in enumerate(MANAGER_EN):
        put(MANAGERS + 5 * k, None, en, 3)
    for base in STADIUM_KANA:
        for k, en in enumerate(STADIUM_EN):
            put(base + 8 * k, None, en, 6)
    for off, kana_text, en in FIXED:
        put(off, kana_text, en, len(kana_text))
    return out
