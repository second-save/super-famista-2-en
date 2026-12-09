# Super Famista 4 (SFC, 1995, Rev 1) recon

LoROM FastROM ($80+ banks), 2 MB already (header $7FD7 = $0B), SRAM 8 KB. Free space is scarce: $FF/$00 runs
>= 4 KB at file 0x49220 (0x6DE0), 0x1A9A40 (0x65C0), 0x1F6E90 (0x9170). Expansion to 4 MB (ExLoROM-free: LoROM
banks $C0+ mirror) to be decided when space runs out.

## Graphics compression
- Same LZ format as SF1-3 (`tools/famlz.py`). Decompressor `$87:804F` (same code as SF3's `$01:804F`); loaders
  `LDA #$00bb / LDY #addr` (either order), `LDX #dest`, `JSL $87:804F` (`tools/lzcat.py` handles SF4: 175 sites,
  87 blocks). `tools/lua/lzlog.lua --var LZ_ENTRY=0x87804F` logs loads.

## Player names
- Kanji teams: name images 40x16 2bpp (5 top tiles, 5 bottom), drawn with fill 1 + outline 3 (SF2/SF3 images had
  no outline). 15 LZ blocks of 23 x 160 bytes (players + pitchers) loaded by `$87:9312..$93D1` into `$7F:1000 +
  $1000 * i`; a team's WRAM records (`$7E:3000`, 64 bytes each, 23 per team) are turned into tiles by `$87:93D5`:
  byte 0 = team id (x $800 + $1000 = its block), byte 3 = image tile index (slot * 10), byte 4 = $FF for images,
  else bytes 3-7 are kana codes (`JSR $9497` per char). Dest = table `$87:9469[byte 1]`.
- 341 images; 126 match SF2/SF3 names by glyph shape (colour-1 pixels, normalized), 215 to read.

## Text engines (all write BG3 map words into a WRAM buffer: `ORA $EE` adds palette / tile high bits)
- `$87:BAC0` byte string: length byte, then tile bytes (tile = byte | $EE). 393 call sites, `LDA #addr / LDX #dest /
  JSL`, string in the CALLER's bank (bank taken from the return address). `$87:BAEA`: same, 8x16 (tile, tile+1 one
  row below, 25 sites). `$87:BA6A`: word strings (length word, tile words), 28 sites, Tryout bubbles (bank $85, one
  call per tile row, e.g. `$85:B153`). `$87:BB18`: hex digit -> tile ($30/$37 offsets).
- Fonts are per-screen BG3 sheets: glyph codes differ per screen (kana 8x16 at tile t / t+1, kanji 16x16 as 4
  tiles). Stadium screen: hiragana sheet in usage order; Tryout bubbles: hiragana in gojuon order at $100 + 2*i.
- Resumable LZ `$83:A6EB` (a slice per frame into $7F; `LDA #addr / STA $50 / STZ $52 / LDA #bank / STA $54`,
  lzcat.sites4b; logger tools/lua/lzlog4b.lua). Many screen gfx/maps are pre-built at boot: metatile maps into
  `$7E:A000+` (e.g. stadium BG3 = idx $B4:DDD0, defs $B4:8A40), gfx into $7F by the team-select setup ($83:AB70..).
- Team select mascots: table `$83:B4A4` (20 addresses then 20 banks). Team name plates: BG3 LZ $A0:A634 (18 x 48x16).
- Stadium name plates: OBJ LZ $99:F12E, 16x16 sprite s = tiles (s//8)*32 + (s%8)*2; plate k = sprites 3k..3k+2.
- Stadium select description (`$83:E1AB`): template map copied from `$7E:DC80`, then per-stadium tile rows from a
  bank-$83 record (`tile = $2100 | byte`; rows of 11 top + 11 bottom bytes).

## Kana font (LZ 0x143F95 = $A8:BF95, 96 glyphs 8x16, code c = tiles 2c (top), 2c+1)
- Order: あ-ろ 0-44, が-べ 45-63, ぼ ぱ-ぽ 64-69, small ぁぃぅぇぉゃゅょっ 70-78, ー 79, then ! ? を, icons, ' . *,
  ランダム. Loaded at BG3 tile $100 (Tryout bubbles: word strings `$87:BA6A` use tile $100 + 2c / +1) and as the
  15th block at `$7F:F000` by the name loader (kana player names: byte = 2c).
- Kana names as bytes 2c: COM rival らいばる at 0x2978E (Tryout), manager names around 0x28C9B (4 chars, standings).

## Screens seen (work/sf4/m, t, L, A, O play sessions)
- Attract: stadium intro cards already English (UMAKA DOME, SINCE/CAPACITY).
- Menu header メニューを選んで下さい + 6 picture labels (1戦勝負 3戦勝負 入団テスト リーグ戦 オールスター オプション).
- Mode select モードを選んで下さい (1P vs COM / 1P vs 2P labels English, 新入団選手一覧).
- Team select チームを選んで下さい, team katakana under the logos (ジャイアンツ), 先攻/後攻 tags.
- Stadium select 球場を選んで下さい。, 12 stadium name plates, description box (capacity, fences, comment).
- Pitcher select 先発投手を選んで下さい (hands 右上 / 右横, ERA, bottom bar 右上投げ 防2.52 スタミナ18), batting order
  打順を決めて下さい (1本 = HR count), scoreboard card (1番. names, プレイボール banner, stadium name).
- In-game HUD: 1回表, 1番. + name, 1本 20打点, 防2.45.
- Tryout (入団テスト): name entry (vertical hiragana grid, SP END), 名前を教えてくれ, profile 個人データを教えてくれ
  (名前 誕生日 守備 投打 好きな色 好きな数; values 外野手 右投右打 赤), events 走塁 遠投 打撃 HR 守備 投球 with bubbles
  (word strings), タイム / POWER / 角度 HUD, 1投 2投, GOAL! / GO! banners, points table.
- League: ひとりではじめから / みんなではじめから / つづきから, 130試合 / 0試合消化.
- Options: イニング数 エラー設定 試合展開 P1オート P2オート サウンド 野次 + values (たまには 白熱戦 なし ステレオ あり).
