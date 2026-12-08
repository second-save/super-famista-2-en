"""SF3 post-game newspaper page labels (BG1, 64x64 cells scrolled with the d-pad).

BG1 tiles LZ $97:907D (block tile k = map tile k), defs LZ $9D:EF82, index lists $1E:E749 + $80*s (s = TL TR BL BR,
one per 32x32 screen; logged by tools/lua/metalog3.lua). Paper = colour 1 (tile 0), label ink 4. Each label: a page
rect whose cells start from their original pixels, the label colours inside `box` turned to bg, then the English.
Changed cells take tiles only label cells used (gfx.label_only_tiles; identical cells share one) through private
metatile copies (gfx.relabel). Player names on this page come from the team name blocks (build_sf3.team_blocks).
"""
import importlib.util
from pathlib import Path

from famlz import decompress
from gfxtext import _get, _put
from sf2mod import load

PAGE_TILES, PAGE_DEFS = 0x0B907D, 0x0EEF82
PAGE_IDX = tuple(0x0F6749 + 0x80 * s for s in range(4))
_bdf = load("text")._bdf
namefont = load("paper").namefont
_spec = importlib.util.spec_from_file_location("sf1_paper", Path(__file__).parents[1] / "sf1" / "paper.py")
_sf1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_sf1)
TINY = _sf1.TINY   # SF1's 3x5 font, for one-cell column headers


def mask(text, font):
    """{(x, y)}, width, height."""
    px, x = set(), 0
    for ch in text:
        if font == "big":   # Spleen 8x16, one cell per letter
            rows = [format(v, "08b").replace("0", ".").replace("1", "#") for v in _bdf()[ord(ch)]]
            w = 8
        elif font == "tiny":
            rows = TINY[ch].split() if ch != " " else ["..."]
            w = len(rows[0]) + 1
        else:
            rows = namefont.GLYPHS[ch]
            w = len(rows[0]) + 1
        px |= {(x + dx, y) for y, r in enumerate(rows) for dx, p in enumerate(r) if p == "#"}
        x += w
    h = max(y for _, y in px) + 1
    return px, x - (0 if font == "big" else 1), (16 if font == "big" else h)


class L:
    """rect (R0, R1, C0, C1) page cells; pieces [(text, centre col)] (a col n.5 centres on a cell boundary; None =
    centred in the rect); box = (x0, y0, x1, y1) rect pixels where erase colours -> bg (default the whole rect)."""
    def __init__(self, rect, pieces, font="big", erase=(4,), bg=1, fill=4, shadow=None, box=None, rot=False, dy=0):
        if isinstance(pieces, str):
            pieces = [(pieces, None)]
        self.rect, self.pieces, self.font, self.erase, self.bg = rect, pieces, font, erase, bg
        self.fill, self.shadow, self.box, self.rot, self.dy = fill, shadow, box, rot, dy

    def cells(self):
        R0, R1, C0, C1 = self.rect
        return [(R, C) for R in range(R0, R1 + 1) for C in range(C0, C1 + 1)]


LABELS = [
    L((3, 4, 3, 9), "BALL KID 2", "small", erase=(1,), bg=3, fill=1, box=(2, 3, 53, 13)),   # 野球くん2 (comic title)
    L((4, 5, 12, 15), "WIN"), L((7, 8, 12, 15), "LOSS"), L((10, 11, 12, 15), "SAVE"),         # 勝投手 敗投手 セーブ
    L((13, 14, 12, 17), "SCORES", erase=(4, 9)),          # 他球場の結果 (other games), over the box's top line
    L((3, 4, 24, 29), "HOMERS", "small", erase=(6, 8), bg=7, fill=8, shadow=6, box=(8, 2, 47, 13)),   # ホームラン
    L((23, 23, 24, 24), "m", "small"),                    # 分 (game length: "8m")
    L((23, 23, 31, 33), "FANS", "small"),                 # 人* (attendance)
    L((24, 24, 54, 57), "XX/XX", "small"),                # ○月×日 (any date)
    L((25, 25, 53, 57), "LUCKY", "small"),                # 大安吉日 (lucky day)
    L((29, 30, 6, 9), "BYE!"),                            # また明日 (see you tomorrow)
    L((1, 17, 58, 59), "NAMCOT SPORTS", erase=(2, 4), bg=3, fill=2, shadow=4, rot=True),   # ナムコットスポーツ banner
    # box score column headers (vertical kanji pairs -> tiny letters)
    L((23, 24, 35, 49), [("AB", 35), ("H", 38), ("AVG", 42.5), ("HR", 46.5), ("SO", 49)], "tiny"),
    L((32, 33, 11, 19), [("AB", 11), ("H", 13), ("HR", 15.5), ("RBI", 17), ("SB", 19)], "tiny"),
    L((32, 33, 30, 39), [("IP", 30), ("H", 33), ("HR", 35.5), ("SO", 37), ("R", 39)], "tiny"),
    L((32, 33, 51, 59), [("AB", 51), ("H", 53), ("HR", 55.5), ("RBI", 57), ("SB", 59)], "tiny"),
    L((48, 49, 30, 39), [("IP", 30), ("H", 33), ("HR", 35.5), ("SO", 37), ("R", 39)], "tiny"),
    L((62, 62, 26, 36), "PLAY FAIR NEXT TIME!", "small"),   # 次回も正々堂々と!! (bottom border)
]


# ---- BG3 text: the page font (tiles = codes) has A-Z / 0-9 at their ASCII codes, . ! ? - at $3A-$3D (. is drawn
# as an ellipsis), space $60. Strings are (code, 0) words; each line has a dakuten-mark row above it, which the game
# draws like text, so English uses mark rows as extra lines.
PUNCT = {".": 0x3A, "!": 0x3B, "?": 0x3C, "-": 0x3D, " ": 0x60}


def codes(s, n):
    assert len(s) <= n and all(c in PUNCT or c.isdigit() or "A" <= c <= "Z" for c in s), s
    s = s.center(n)
    return bytes(b for c in s for b in (PUNCT.get(c, ord(c)), 0))


# Captions under the photo: 12 records of 56 bytes at $06:E9C8 (marks 14, text 14), picked through the 3-byte pointer
# table $06:E98C -> 2 lines of 14.
CAPTIONS = 0x369C8
CAPTION_TEXT = [
    "WE ALL WAITED|FOR THIS!",          # みんなまってた このときを!
    "A TEARFUL|CHAMPIONSHIP!",          # なみだなみだの ゆうしょう!
    "THE GREATEST|EVER!!!",             # しじょうさいきょうだぜ!!!
    "THE BATS|EXPLODE!",                # きょういの打せん さくれつ!
    "A WIN THAT|FEELS GREAT!!",         # スカッとしたぜ! この勝利!!
    "THE HIT THAT|MADE A HERO!",        # オトコをあげた この1打!
    "A HUGE PLAY|IN THE CLUTCH",        # ここいちばんにデッカイしごと
    "YES! WHAT A|DRAMATIC HIT!",        # やった! ゲキてきなこの1打
    "IF ONLY NOT|FOR THAT PITCH",       # くやまれる あのいっきゅう!
    "HEADS HANG|LOW IN DEFEAT",         # ガックリと うなだれるナイン
    "THEY VOW TO|WIN NEXT TIME",        # こんどこそはとさいきをちかう
    "WHAT HAPPENED?|NOT THEMSELVES",    # どうした! いつもとちがうぞ!
]
# Manager quotes: 120 x 2 lines of 32 bytes (marks 8, text 8) from $06:CB8C, picked through the pointer table
# $06:C934 (one pointer per line) -> 4 lines of 8. Managers: Nagashima (Giants) first; Nomura's ID baseball; Carp
# Hiroshima dialect; Kansai; then the joke teams: sea lions (ORK), crabs, horses.
QUOTES = 0x34B8C
QUOTE_TEXT = [
    "FOREVER|AND EVER|IMMORTAL",        # えいきゅうに ふめつです!
    "KAZU TOO|DID VERY|WELL!",          # かずしげもですね よくやりましたー
    "IN TOTAL|IT WAS|GOOD|YOU KNOW",    # トータルてきにー よかったですねー
    "SO TO|SPEAK|NO|TROUBLE!",          # いわゆるですねー ノートラブル
    "SO TO|SPEAK|BY THE|BOOK!",         # いわゆるひとつの セオリーどおり
    "A NICE|GAME|YOU KNOW",             # ナイスゲームな わけですねー
    "MY GUT|FEELING|JUST|FLASHED!",     # ちょっかんがねー ひらめきましたー
    "WELL!|THAT WAS|EXCITING",          # いやーエキサイト しましたですねー
    "HMMM...|WAS IT A|MISTAKE?",        # うーんミステイク でしたかー
    "THE|SPIRIT|OF IT|I GUESS",         # スピリッツのー さといいますかー
    "HMMM...|HOW|SHALL I|PUT IT?",      # うーん…… どうなんでしょう
    "SO TO|SPEAK|TOO MANY|HITS?",       # いわゆるー 打たれすぎですか
    "TOUGH|RIGHT TO|THE VERY|END",      # さいごのさいご まで くるしかった
    "THEY|GAVE IT|THEIR|ALL!",          # せいいっぱい やってくれたね
    "A CALM|GAME TO|WATCH!",            # あんしんして みていられたね
    "EVERYONE|HIT WELL|I THINK",        # みんなよく打って くれたとおもう
    "WE HAD|TO WIN|AT ANY|COST!",       # なにがなんでも 勝ちたかった
    "PITCHERS|REALLY|HUNG IN|THERE!",   # 投手が よく がんばってくれた
    "THAT ONE|MOMENT|DECIDED|IT ALL",   # あの ばめんが すべてだったね
    "HE IS A|MAN YOU|CAN|COUNT ON",     # やはり たよりに なる オトコだな
    "IT CAME|DOWN TO|TENACITY",         # しゅうちゃくしんの さがでたよ
    "WANTED|THE WIN|TOO MUCH",          # 勝ちたいという きもちがですぎた
    "SLUGGERS|MUST HIT|OR ELSE|...",    # 打つべき ひとが 打たないと……
    "PITCHERS|NEED|MORE|GRIT...",       # 投手が もっと ねばらないと……
    "WINNING|IS EASY|HOLDING|IS HARD",  # 勝つは やすし 守るは かたし
    "WHAT CAN|I SAY...|DEEPLY|MOVED...",   # なんというか…… かんむりょう……
    "IF ONLY|EVERY|GAME WAS|THIS...",   # いつも こうなら ええんやが……
    "IT MEANS|WE HAVE|GOTTEN|STRONGER",   # つよく なっとる ゆうことや
    "THIS IS|WHAT ID|BASEBALL|IS!",     # これこそ IDやきゅうや!
    "WINNING?|THEN THE|SAME|UNDIES!",   # 勝っとるときは したぎをかえない
    "LADY|LUCK WAS|ON OUR|SIDE",        # 勝利の めがみが ついとった
    "THEY|REALLY|DID|GREAT",            # ホントに よく やってくれた
    "I WAS|BORN|UNDER AN|ILL STAR",     # めぐまれんホシの したにうまれとる
    "I AM|FATED|TO|SUFFER",             # ワシはくろうする うんめいなんや
    "BACK TO|SQUARE|ONE THEN",          # 1からやりなおし ちゅうこっちゃ
    "ARE THEY|GOOD OR|CAN WE|NOT HIT?",   # あいてがいいのか ウチが打てんのか
    "THEY|REALLY|CAME|THROUGH!",        # ホントよくやって くれたよなあ
    "SO GLAD!|I COULD|BURST!|GAHAHA!",  # うれしくてたまん ねえよ! がははは
    "STILL|JUST|CHICKS!|GAHAHA..",      # まだヒヨっこだよ がははは………
    "WE CAN|HIT WAY|BETTER|HEY!",       # もっと 打てるん じゃねえか オイ
    "LISTEN|LIFE IS|LONG|PAL!",         # オレはよお じんせいながいぜ
    "WINNING|SURE|FEELS|GOOD!",         # 勝つってなあ やっぱりいいよな
    "THIS IS|BASEBALL|GOT IT|HEY?!",    # これがやきゅうだ わかるか おい!
    "NOW THAT|REALLY|FIRED ME|UP!",     # ホントもえさせて くれるじゃねえか
    "WINNING|EVERY|GAME IS|BORING!",    # ぜんぶ勝ったらヨ つまんねえだろ
    "THIS IS|JUST HOW|LOSING|GOES",     # まけるときっての は こんなもんよ
    "WE|DESERVED|TO LOSE|THAT ONE",     # こりゃあ まけて とうぜんだわな
    "SOME|DAYS ARE|LIKE|THIS",          # たまには こんな 日も あるわな
    "BOY OH|BOY I AM|HAPPY!",           # わしゃあのうー うれしいのうー
    "WHAT A|LUCKY|FELLA|I AM!",         # しあわせもん じゃのうー
    "THE|OTHER|TEAM WAS|WEAK!",         # あいてがのうー よわいけえのうー
    "WHOEVER|COMES|CARP|PREVAIL!",      # どんなあいてでも コイコイじゃのう
    "WE WILL|WIN THE|NEXT ONE|TOO!",    # つぎも また 勝っちゃるけえー
    "WE WIN|BECAUSE|WE WORK|HARD!",     # がんばっとるけえ 勝てるんじゃい
    "THE PLAN|WORKED|LIKE A|CHARM!",    # さくせんがみごと に きまったのう
    "WHAT A|CLUTCH|HIT THAT|WAS!",      # あそこでのうー よう打ったのうー
    "DID I|MAKE THE|WRONG|CALLS?",      # さいはいミス じゃったかのうー
    "I AM|JUST|OUT OF|LUCK...",         # わしゃあのうー ついてないのうー
    "A CARP|STUCK IN|THE MUD!",         # ドロぬまのコイ じゃのうー
    "A CARP|ON THE|CHOPPING|BLOCK...",  # まないたのコイ じゃけん トホホ
    "WAHOO!!|I AM SO|HAPPY!!",          # うわーーい!! うれしーよー!!
    "HOW I|DREAMED|OF THIS|DAY!",       # この日をどれだけ ユメみたことか
    "STILL|SOFT! WE|CAN HIT|MORE!",     # まだ あまいね! もっと 打てるよ
    "THAT WAS|AN EASY|GAME!!",          # らくな てんかい だったよー!!
    "A WIN TO|BUILD ON|FROM|HERE!!",    # こんごにつながる 勝利だよ!!
    "PITCHING|HITTING|BOTH|GREAT!",     # 投打ともに よくやったよ!
    "NEVER|OVER|TILL|THE END",          # さいご まで わからないねえ
    "WHAT A|BLAZING|GAME!!!",           # もえる しあい だったね!!!
    "NO|COMMENT!|I AM|GOING!",          # はなしたくない! わしゃ かえる!
    "WE HAD|OUR|CHANCES|BUT...",        # チャンスは ねえ あったんだが……
    "WITH|STARTERS|LIKE|THAT...",       # せんぱつが あれでは…………
    "THEY ARE|REALLY|STRONG|SIGH...",   # ホントつよいねえ トホホ………
    "THE GUYS|DID|GREAT|TODAY!",    # みんなようやって くれよったでー!
    "WE DID|IT! WE|ARE THE|CHAMPS!",    # やったでー! ゆうしょうやー!
    "THIS!|THIS IS|OUR|BASEBALL",       # これや!これが ウチのやきゅうや
    "AN EASY|ONE!|GAHAHA..",           # ラクやったでー! がははは…………
    "WELL A|WIN IS|A WIN",              # まあ 勝ちゃあ ええわい
    "WINNING|SUITS|ME JUST|FINE!",      # わいには 勝利が ようにあうでー
    "WHAT|HITTING!|I MEAN|IT!",         # よう打ってくれた でー いやほんま
    "A REAL|THRILLER|OF A|GAME!",       # シビれるしあいを みせてもろうたで
    "A|PATHETIC|GAME",                  # なさけない しあいやったで
    "WE|PLAYED A|LOUSY|GAME",           # しょうもない しあいしてもうた
    "NEVER|USING|HIM|AGAIN!!",          # もう アイツは つかわん!!
    "WHY DOES|IT HAVE|TO BE|SO SAD?",   # なにが かなしゅ うて こないに
    "SO|HAPPY!!|ORK!|ORK!",             # うれしいよー!! オウッ!オウッ!
    "ORK!ORK!|CHAMPS!|ORK!",            # オウッ!オウッ! ゆうしょおうっ!
    "ORK!ORK!|WE ARE|TOUGH!|ORK!",      # オウッ!オウッ! つよいだろオウッ
    "THEY|ARE WEAK|ORK!ORK!",           # あいてがヨワイよ オウッ!オウッ!
    "SEA|LIONS|WIN TOO!|ORK!ORK!",      # アシカも かつぞ オウッ!オウッ!
    "ORK ORK!|WE DID|IT!|ORK!",         # オウオウオウッ! やったね オウッ
    "SEA LION|HEAVEN!|ORK!",            # アシカみょうりに つきるよ オウッ
    "OORRK!!!|THE|BEST!!",              # オウーーッ!!! サイコーだぜ!!
    "SO|BITTER!|OWOOO|HOO HOO",         # くやしいよおうっ オウーンウンウン
    "JUST|AWFUL!!|ORK ORK!|WOOO",       # あきれるねっ!! オウオウ!ウオー
    "IT IS|MY FAULT|ORK ORK",           # オレの せいだよ オウッ オウッ
    "ANGRY|SEA LION|IS SCARY|ORK!",     # アシカおこらすと コワイぜ!オウッ
    "WE DID|IT!|HAPPY|CRABCRAB",        # やったガニーー! うれしいカニカニ
    "BUBBLE|BUBBLE!|A DREAM|CRAB!",     # ブクブクブクブク ユメみたいだガニ
    "WE ARE|STRONG!!|UNBEATEN|CRAB!!",  # つよいガニ!! まけないガニ!!
    "EASY|CRAB!|CRABCRAB|CRABCRAB",     # ラクだったガニ! カニカニカニカニ
    "WELL|DONE!|CRAB!",                 # がんばったガニ よくやったガニ
    "SO|EXCITED|I FOAMED|CRAB!",        # こうふん して アワふいたガニ!
    "CRAB!|CRAB!|WHAT A|THRILL!!",      # カニッ!カニッ! しびれるガニ!!
    "WHAT A|GREAT|GAME|CRAB!",          # すばらしい しあいだったガニ
    "NO|GOOD...|BUBBLE|BUBBLE",         # だめだ…………… ブクブクブクブク
    "PATHETIC|CRAB!|BLUB!|BLUB!",       # なさけないガニ! ブクッ!ブクッ!
    "CRAB|PATIENCE|HAS RUN|OUT!",       # カニんぶくろの オがきれたガニ!
    "WHAT|THE|CRAB!!",                  # なんだ カニやろう!!
    "HORSE|HEAVEN!|NEIGH!",             # ウマみょうりに つきるぜ ヒヒン
    "NEIIIGH!|NEIGH|NEIGH!|NEIIIGH!",   # ヒヒーンヒンヒン ヒヒヒヒヒヒーン
    "WE DID|IT! CLIP|CLOP! SO|HAPPY!",  # やったぜパカパカ うれしいパカパカ
    "NICE|PLAY!|NEIGH!|NEIGH!",         # ウマい プレーだ ヒヒーンヒヒーン
    "WELL|DONE!|NEIGH|NEIGH!",          # ウマくやったねー ヒンヒンヒヒーン
    "HOW WAS|THAT?|NEIGH!|NEIGH!",      # どんな もんだい ヒヒン!ヒヒン!
    "SO|EXCITED!|BRRR!|BRRR!",          # こうふん したよ ブルルーブルルー
    "WHAT A|THRILL!|CLIPCLOP|NEIGH!",   # シビれたねー! パカパカ ヒヒン
    "SO|BITTER!!|BRRR!|BRRR!",          # くやしいー!! ブルルーブルルー
    "WE|LOST...|NEIGH...|NEIGH...",     # まけちゃった…… ヒヒーンヒヒーン
    "NOT|GOING|WELL...|NEIGH...",       # ウマくいかないね ヒンヒンヒヒン
    "NEIGH!|WEAK|HITTING|LOST IT",      # ヒヒーンヒンヒン ヒン打で まけた (貧打 pun)
]
# Stadium names: $03:D333 marks / $03:D33A text (6 + $FF) and $03:D347 / $03:D34E, written by $03:D0A5 / $03:D02C
# between the BG1 stars of the attendance line.
STADIUM_NAMES = [(0x1D333, 0x1D33A, "YUMMY"), (0x1D347, 0x1D34E, "HARBOR")]


def text_edits(orig):
    raw = {}
    assert len(CAPTION_TEXT) == 12 and len(QUOTE_TEXT) == 120
    for k, t in enumerate(CAPTION_TEXT):
        a, b = t.split("|")
        raw[CAPTIONS + 56 * k] = codes(a, 14) + codes(b, 14)
    for k, t in enumerate(QUOTE_TEXT):
        lines = t.split("|") + [""] * (4 - len(t.split("|")))
        raw[QUOTES + 64 * k] = b"".join(codes(s, 8) for s in lines)
    for marks, text, name in STADIUM_NAMES:
        assert orig[marks + 6] == orig[text + 6] == 0xFF and len(name) <= 6
        raw[marks] = bytes([0x60] * 6)
        raw[text] = bytes(PUNCT.get(c, ord(c)) for c in name.center(6))
    return raw


# ---- headline sprites (16x16, OBJ $100+): a 64x64 team glyph (4x4 sprites) and a 64x96 phrase (4x6), each read from
# an LZ block chunk through 3-byte pointer + 3-byte offset tables: teams $03:D710 (16 entries), phrases $03:D770 (10).
# Sprite (r, c) of a chunk at tile B = tiles B + (r % 2) * 8 + c * 2 + (r // 2) * 32 (and +1, +16, +17).
TEAM_HEADS, PHRASE_HEADS = (0x1D710, 16), (0x1D770, 10)
TEAM_GLYPHS = {1: "S", 2: "BS", 3: "D", 4: "T", 5: "C", 6: "L", 7: "F", 8: "M", 9: "BU", 11: "H", 12: "NS", 13: "R",
               14: "SL", 15: "J"}   # ヤ 横浜 竜 虎 赤ヘル レオ 親分 ロッテ 猛牛 鷹 ナムコ アッ カッ ウケ; 0 (G) and 10 (ORIX) are logos
PHRASES = {0: "CHAMPS|!!", 1: "SO|CLOSE!", 2: "WOW!|WHAT A|GAME!", 3: "TORN|TO|SHREDS", 4: "WALK|OFF!!",
           6: "BIG|COME|BACK!", 8: "EASY|WIN!!"}   # 優勝 一歩およばず! シビレた!! ガッカリズタボロ サヨナラ!! 大逆転 快勝!!やったぜ


def head_table(orig, at, n):
    from gfx import lorom
    return [(lorom(int.from_bytes(orig[at + 3 * k:at + 3 * k + 3], "little")),
             int.from_bytes(orig[at + 3 * (n + k):at + 3 * (n + k) + 3], "little")) for k in range(n)]


def _head(text, rows):
    """Redraw one chunk: erase it, then the lines of text (big caps scaled to fit) in its most common colour, outlined
    in the colour that most often borders transparency."""
    from collections import Counter
    sf2p = load("paper")

    def fn(b, base):
        cv = sf2p.Canvas(b, [(c * 16, r * 16, base + (r % 2) * 8 + c * 2 + (r // 2) * 32)
                             for r in range(rows) for c in range(4)])
        W, H = 64, rows * 16
        nb = ((1, 0), (-1, 0), (0, 1), (0, -1))

        def ring(inside):   # colours of the pixels that touch `inside` (a predicate) but are not in it
            return Counter(cv.get(x, y) for x, y in cv.at if cv.get(x, y) and not inside(x, y) and any(
                inside(x + a, y + b2) for a, b2 in nb))
        empty = lambda x, y: (x, y) not in cv.at or not cv.get(x, y)
        outer = ring(empty).most_common(1)[0][0]                                    # outermost edge
        inner = ring(lambda x, y: not empty(x, y) and cv.get(x, y) == outer)
        inner = next((c for c, _ in inner.most_common() if c != outer), outer)    # the ring inside it
        body = Counter(cv.get(*p) for p in cv.at if cv.get(*p) not in (0, outer, inner))
        fill = body.most_common(1)[0][0] if body else inner
        cv.erase(range(1, 16))
        lines = text.split("|")
        gap, lh = 4, (H - 6 - 4 * (len(lines) - 1)) // len(lines)
        for i, line in enumerate(lines):
            pts = sf2p.big_text(line)
            w, h = max(x for x, _ in pts) + 1, max(y for _, y in pts) + 1
            pts = sf2p.big_text(line, min((W - 6) / w, 4), min(lh / h, 4))
            w, h = max(x for x, _ in pts) + 1, max(y for _, y in pts) + 1
            x0, y0 = (W - w) // 2, 3 + i * (lh + gap) + (lh - h) // 2
            sf2p.stamp(cv, pts, x0, y0, outer, outer, 2)
            sf2p.stamp(cv, pts, x0, y0, fill, inner, 1)
    return fn


def headlines(orig):
    from gfx import DESCRIPTORS
    lz = {}
    for (at, n), texts, rows in ((TEAM_HEADS, TEAM_GLYPHS, 4), (PHRASE_HEADS, PHRASES, 6)):
        table = head_table(orig, at, n)
        for k, (src, off) in enumerate(table):
            DESCRIPTORS.setdefault(src, [])
            if at + 3 * k - 3 not in DESCRIPTORS[src]:
                DESCRIPTORS[src].append(at + 3 * k - 3)   # relocate() writes the pointer at descriptor + 3
            if k in texts:
                lz.setdefault(src, []).append(lambda b, f=_head(texts[k], rows), t=off // 32: f(b, t))
    return lz


def render(lab):
    """{(x, y) rect pixels: colour}."""
    R0, R1, C0, C1 = lab.rect
    W, H = (C1 - C0 + 1) * 8, (R1 - R0 + 1) * 8
    img = {}
    for text, col in lab.pieces:
        px, w, h = mask(text, lab.font)
        if lab.rot:   # clockwise: reads top to bottom
            px, w, h = {(h - 1 - y, x) for x, y in px}, h, w
        x0 = (W - w) // 2 if col is None else round((col - C0) * 8 + 4 - w / 2)
        y0 = (H - h) // 2 + lab.dy
        for x, y in px:
            if lab.shadow is not None:
                img.setdefault((x + x0 + 1, y + y0 + 1), lab.shadow)
            img[x + x0, y + y0] = lab.fill
    assert all(0 <= x < W and 0 <= y < H for x, y in img), (lab.pieces, W, H)
    if lab.box:
        x0, y0, x1, y1 = lab.box
        assert all(x0 <= x <= x1 and y0 <= y <= y1 for x, y in img), (lab.pieces, lab.box)
    return img


def paper(orig):
    from gfx import Meta, label_only_tiles, relabel
    blk = decompress(orig, PAGE_TILES)[0]
    defs = bytearray(decompress(orig, PAGE_DEFS)[0])
    meta = Meta(orig, PAGE_IDX, defs)

    def sc(R, C):
        return (R // 32) * 2 + C // 32, R % 32, C % 32

    cells = {sc(R, C) for lab in LABELS for R, C in lab.cells()}
    pool = {"blank": 0, "free": label_only_tiles(orig, defs, PAGE_IDX, cells), "seen": {}}
    new, raw = [], text_edits(orig)
    for lab in LABELS:
        img = render(lab)
        R0, _, C0, _ = lab.rect
        out = {}
        for R, C in lab.cells():
            e = meta.get(*sc(R, C))
            src, hf, vf = (e & 0x3FF) * 32, e >> 14 & 1, e >> 15
            cell = bytearray(32)
            for y in range(8):
                for x in range(8):
                    X, Y = (C - C0) * 8 + x, (R - R0) * 8 + y
                    v = _get(blk, src, 7 - x if hf else x, 7 - y if vf else y)
                    bx = lab.box or (0, 0, 1 << 16, 1 << 16)
                    if v in lab.erase and bx[0] <= X <= bx[2] and bx[1] <= Y <= bx[3]:
                        v = lab.bg
                    _put(cell, 0, x, y, img.get((X, Y), v))
            out[R, C] = cell
        for (R, C), cell in out.items():
            s, r, c = sc(R, C)
            o, b = meta.own(s, r, c)
            raw[o] = b
            at = meta._at(s, r, c)   # clear the flips: the cell image is already upright
            meta.defs[at:at + 2] = (meta.get(s, r, c) & 0x3C00).to_bytes(2, "little")
            relabel(meta, new, s, {(r, c): None if cell == bytes(blk[:32]) else bytes(cell)}, pool, raw)

    def tiles(b):
        for t, img in new:
            b[t * 32:t * 32 + 32] = img

    def defs_fn(b):
        b[:] = meta.defs
    return {PAGE_TILES: [tiles], PAGE_DEFS: [defs_fn], **headlines(orig)}, raw
