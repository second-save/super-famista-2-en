# Super Famista 3 (SFC, 1994) recon

LoROM, 1 MB, no header, SRAM 8 KB. Code differs from SF2 (same ideas, new addresses).

## Graphics compression
- Same LZ format (`tools/famlz.py`). Decompressor `$01:804F` (PHP; A = source bank, Y = address, X = dest,
  DB = dest bank). A second copy at `$03:A80C` writes to `$7F` long (source pointer in [$00]).
  `tools/lua/lzlog.lua --var LZ_ENTRY=0x01804F` logs the loads.

## Teams and player records
- 16 teams, id = team*2 in record byte 0: 0..$18 = 13 kanji teams (12 NPB + Namco Stars), $1A/$1C/$1E = the three
  EDIT teams (アッシーズ, カットバス, ウケローズ) with kana names.
- ROM records: team t at file 0x3745 + t*0x2E0 (`$00:B745`): 18 x 32 bytes (byte 0 team id, 1 slot, 2 position,
  3-7 = 5 name codes, kanji teams 0), then 5 pitcher records of 32 bytes (no name).
- Edit teams live in SRAM `$70:1500` / `$1800` / `$1B00` (stride $300); a game copies a team's records to WRAM
  `$7E:3000+` (`$04:9284`, 64 bytes per record: the 32-byte record + 32 zero bytes).
- Scouting pool (選手発掘): ~160 more kana-named candidates as 32-byte records around file 0x2D662-0x2EA82,
  byte 0 = region.

## Name images
- Team table `$01:83BC`, 4 bytes per team (addr, bank): LZ block of 18 x 160-byte name images (40x16, 2bpp, 5 top
  tiles then 5 bottom) for kanji teams; teams 13-15 all point at `$99:E90F`, a 4096-byte 8x16 kana font
  (char code c = tile c (top) and c+1 (bottom); あ=0, い=2, ...). Loaded at `$01:836E` for $0400/$0402 to
  `$7F:2000` / `$7F:3000`, then the whole `$7F:0000-$3FFF` is DMA'd to VRAM word $2000 (BG3 chr): BG3 tile
  $200 + n = name area of side 0, $300 + n side 1.
- Draw sites test `team >= $1A`: kanji path maps tile base + slot*10 + 0..4 / 5..9 (e.g. `$05:CB5A`); kana path
  maps code, code+1 per char (`$05:CB95`). ~15 sites (`29 FF 00 C9 1A 00 B0`).
- 156 of 234 kanji images are byte-identical to SF2 images (English names reuse games/sf2/names.tsv).

## Screens seen
- Title (katakana logo スーパーファミスタ3). Menu: header メニューを選んで下さい, panel labels already English
  (vs COM, vs 2P, SCORE BOOK, LEAGUE, TEAM EDIT, OPTION).
- Team select: header, team name plates (スワローズ...), 先攻 / 後攻, DH plate. Stadium select: header + names
  (らまかドーム, みなとのよこ). Pitcher select header (先発投手を選んで下さい), hands 右/左/右横.
  Batting order 打順を決めて下さい. Scoreboard NEXT BATTER (English). In-game: 1回表, 本, 打点, 防.
- TEAM EDIT: エディットチームを選んで下さい, エディットモード + 6 buttons (選手発掘 成長選手 打順変更 選手名変更
  チーム初期化 終了), 名前変更 list (代. 先. 抑. prefixes), kana name-entry grid (hiragana only, SP END, 5 chars),
  scouting: 地域を選んで下さい (map), 選手を決めて下さい with profile (名前 出身 能力 右投右打 ポジション 打率 本 打点 歳).
