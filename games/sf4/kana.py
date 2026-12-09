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


# Tryout bubbles ($87:BA6A word strings, bank $85): per line a top-row string then a bottom-row string, each a word
# count then tile words. English uses the kana font (tile $100 + 2c top, +1 bottom); {A} / {B} keep the pad icons.
# (top string offset, word count): the English line is padded with spaces to that count.
ICONS = {"A": ((0x3EF8, 0x3EF9), (0x3EFA, 0x3EFB)), "B": ((0x36FC, 0x36FD), (0x36FE, 0x36FF))}
BUBBLES = [
    (0x2B153, 18, "Circle the bases;"),       # ダイヤモンド1周のタイムを計る。
    (0x2B19F, 16, "mash {A} to run!"),        # Aを連打して走ってくれ。
    (0x2B1E3, 20, "Mash {A} for power,"),     # Aを連打でパワーをためて、角度メ
    (0x2B237, 20, "watch angle, then {B}"),  # ーターの動きを見ながらBで投げろ。
    (0x2B28B, 20, "Hit at the targets."),     # 置いてある的をねらって、ボールを打
    (0x2B2DF, 18, "10 pitches in all."),      # つこと。球は全部で10球だ。
    (0x2B32B, 20, "Hit for distance!"),       # 打球の飛距離を計る。なるべく
    (0x2B37F, 17, "You get 3 balls."),        # 遠くへ飛ばせ。球は3球だ。
    (0x2B3C7, 20, "Field 10 hit balls."),     # ノックを10本受けてもらう。打球
    (0x2B41B, 17, "React quickly!"),          # の方向にすばやく反応しろ。
    (0x2B463, 20, "Pitch at targets."),       # 的をねらってボールを投げろ。ポイント
    (0x2B4B7, 19, "Mind stance & aim."),      # は、立ち位置と投げるコースだ。
    (0x2B507, 16, "Good work today!"),        # おつかれさま。よくがんばったな。
    (0x2B54B, 17, "Now, the results!"),       # それでは結果を発表するぞ。
]


def bubble_words(text):
    """English bubble line -> (top words, bottom words)."""
    top, bot = [], []
    i = 0
    while i < len(text):
        if text[i] == "{":
            t, b = ICONS[text[i + 1]]
            top += t
            bot += b
            i += 3
            continue
        c = 80 if text[i] == " " else ENGLISH.index(text[i])
        top.append(0x100 + 2 * c)
        bot.append(0x101 + 2 * c)
        i += 1
    return top, bot


def bubbles(orig):
    out = {}
    for off, n, en in BUBBLES:
        assert orig[off] | orig[off + 1] << 8 == n, hex(off)
        bot_off = off + 2 + 2 * n
        assert orig[bot_off] | orig[bot_off + 1] << 8 == n, hex(off)
        top, bot = bubble_words(en)
        assert len(top) <= n, (en, len(top), n)
        for at, ws in ((off, top), (bot_off, bot)):
            ws = ws + [0x100 + 2 * 80 + (at == bot_off)] * (n - len(ws))
            out[at + 2] = b"".join(w.to_bytes(2, "little") for w in ws)
    return out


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
    out.update(bubbles(orig))
    return out
