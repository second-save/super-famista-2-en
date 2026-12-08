# Super Famista 2 (SFC, 1993) recon

LoROM, 1 MB, no header. Not a byte copy of SF1's code: same ideas, different addresses.

## Graphics compression
- Same LZ format as SF1 (`tools/famlz.py` works as is). Decompressor `$04:8E7C` (DP $00-$04; A = source bank,
  Y = source address, X = dest, DB = dest bank). `tools/lua/lzlog.lua --var LZ_ENTRY=0x048E7C` logs the loads.

## Player records
- 500 records x 32 bytes at file 0x27E40 (`$04:FE40`, crosses into bank $05). `tools/sf2_roster.py` dumps them.
  Records 0-13 are blank (all $FF). Byte 0 = slot in team (0-17), byte $0C = team / group.
- Bytes 2-11 = name: 5 codes (16-bit) into the 8x16 kana font at `$7F:0000` (code*16 = byte offset, blocks
  `$1D:CB79` + `$1F:835D`, 2bpp). Or `FFFF` at bytes 2-3 = kanji name: a ready-made 40x16 image (one colour,
  160 bytes: 5 top tiles then 5 bottom tiles) at `$7F:team*$1000 + slot*160`; bytes 4-11 then hold the last
  4 kana of the reading (立浪 -> つなみ), which nothing reads.
- Kanji teams (records 14-247, team bytes 02-0E): 12 NPB 1993 teams + Namco (0E). Image blocks are LZ, 18 names
  (2880 bytes) each, loaded to `$7F:2000-$E000` (team 02 = `$0F:D10D` Chunichi, 04 = `$0F:94BB` Yakult ...).
- Kana teams (records 248-499): 14 joke teams (winds, planets, Osaka dialect, flowers, fruit, scientists, gems,
  herbs, rakugo, sweets, body parts, sushi, sumo moves, regional food). Team byte 0F/10/11 is shared by
  four teams each, so (team, slot) is not unique for these.
- In a game the two teams' records sit in WRAM at `$7E:A100+` / `$7E:B900+` (pointers `$2812` / `$2814`), one
  record per $100 bytes: the ROM record at +0, its rendered name (10 tiles) at +$60 (top row) / +$B0 (bottom).

## Name drawing
- `$02:ED6B`: for both teams, `$02:ED7C` fills each record's name bitmap: font path (`$02:ED96`, 5 chars x 2
  tiles) or kanji image path (`$02:EDCD`, 160-byte copy). The only code that reads name bytes 2-11 (static scan
  for `$0102/$0103,y` and a read watch over a whole COM game). Screens then DMA the bitmaps (NMI DMA `$00:833A`).
- Starting-pitcher screen: names on BG3 (2bpp, chr word $3000, map $5800), tiles $150-$16D / $250-$26D.

## Screens seen
- Title: katakana logo スーパーファミスタ2. Menu: 公式戦, きみがヒーロー!, オールスター, ドラフト + header
  メニューを選んで下さい. Mode select (1P vs COM / 1P vs 2P already English), チームを選んで下さい, 先 / 後,
  球場を選んで下さい (stadium names e.g. 神宮の森), 先発投手を選んで下さい, in-game panel, ストライク / アウト /
  チェンジ sprites.
