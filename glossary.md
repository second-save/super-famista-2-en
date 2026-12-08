# Glossary (all five games)

## Player names
- Japanese players: simplified Hepburn surname, no macrons (おお/おう -> o, うう -> u): `tools/romaji.py`.
  Morpheme boundaries by hand: おおうち Ouchi, まつうら Matsuura.
- Name + given-name fragment (two players share a surname): keep the fragment, space-separated:
  すずきけん Suzuki Ken, かとうてつ Kato Tetsu, さとうよし Sato Yoshi.
- Foreign players: their real surname (ライアル Ryal, オマリー O'Malley, パチョレク Paciorek, デストラデ Destrade,
  ブライアン Bryant, ブーマー Boomer, トレーバー Traber, ウインタス Winters).
- Joke teams: translated when the word has an English equivalent (ぺんぎん Penguin), romanized for proper names
  (samurai, mountains, Buddhist guardians, regional dishes). Dinosaurs stay truncated like the original
  (とりけら Tricera). Full list: games/sf1/names.tsv (`check` = unsure, verify).

## Modes and menus (SF1)
- 公式戦 League / 紅白戦 Exhibition / オールスター All-Star / ドラフト Draft (menu panels and title ovals).
- Screen headers "XをXして下さい": MENU SELECT, MODE SELECT, TEAM SELECT, PITCHER SELECT, BATTING ORDER.
- Draft list: [P] [C] [1B] [2B] [3B] [SS] [LF] [CF] [RF]; 右投左打 -> R/L (throws/bats); 評価 -> Rank.
- In-game: 回 inning -> TOP n / BOT n; 防 ERA; 本 HR; 右/左/両 R/L/S; 代打 PINCH HITTER, 代走 PINCH RUNNER,
  リリーフ RELIEF PITCHER, しゅびこうたい FIELDER CHANGE.
