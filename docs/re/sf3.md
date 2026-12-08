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

## Post-game newspaper
- Page: BG1 64x64 (tiles LZ `$97:907D`, defs LZ `$9D:EF82`, 4 index lists `$1E:E749`+$80*s, descriptors $03:B028 /
  $03:B06C), BG3 text (font codes: A-Z/0-9 ASCII, `. ! ? -` $3A-$3D, space $60, 打投勝利 $5C-$5F, 延長回手日攻守敗
  $21-$28; `゛` $3E `゜` $3F as a mark row above each line). Player names: name image blocks via the 3-byte copies of
  the team table at `$03:B411` and `$06:A91C`.
- Captions `$06:E9C8`: 12 x 56 bytes (14 mark words, 14 text words), 3-byte pointers at `$06:E98C` (20 entries).
  Quotes `$06:CB8C`: 120 x 2 lines of 32 bytes (8 mark words, 8 text words), pointers per line at `$06:C934` (200).
  Stadium names: byte strings with $FF ends at `$03:D333`/`$D33A` and `$03:D347`/`$D34E` (marks, text; capacity
  `$03:D32D` / `$D341`), written by `$03:D0A5` / `$03:D02C`.
- Headline sprites (16x16, OBJ $100+): team glyph 64x64 = 4x4 sprites from LZ chunk (table `$03:D710`: 16 x 3-byte
  pointer, then 16 x 3-byte offset), phrase 64x96 = 4x6 (table `$03:D770`: 10 + 10). Sprite (r, c) of a chunk at
  tile B = B + (r%2)*8 + c*2 + (r//2)*32. Photo = OBJ pal 2 tiles $000-$084. All sprites only while the left page
  shows.
- Comic 野球くん2: BG3 2bpp tiles at $100+ from one of 18 LZ blocks (`$03:CC2E`), map from raw metatiles (defs
  `$03:CCE2`, index `$03:CD18`, 7x24 cells), picked at random by `$03:CBE0`.
