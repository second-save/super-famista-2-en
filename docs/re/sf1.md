# Super Famista 1 (SFC, 1992) recon

LoROM, 1 MB, no header. sha1 in `rom.sha1`. Assemblers on this Mac: ca65/ld65 and wla-65816 (Homebrew); no asar.

## Player records
- 504 records x 32 bytes at file 0x8000-0xBEFF (CPU $01:8000), plain (no compression). `tools/sf1_roster.py`
  dumps them to `work/sf1_roster.tsv`; decode -> encode is byte-exact for all 504.
- Bytes 0-9: name, 5 cells of (glyph, mark). Glyph = BG3 font tile - $60 (table in `tools/sf1_roster.py`:
  $01 あ ... gojuon hiragana, $34 ア ... katakana, $00 blank). Mark $67 = dakuten (tile $C7), $68 = handakuten ($C8).
  Rest = stats/handedness (not decoded yet).
- Groups: 0-~215 real 1992 NPB players (12 teams), 216-233 US city names, 234-255 Namco characters
  (ぴの, まっぴい, わぎゃん, ぱっくまん...), 256-503 joke teams (colours/red things, monsters, cold things, samurai,
  sea life, dinosaurs, battleships, animals, Buddhist guardians, cards/chess, birds, sky, mountains, regional food).

## Name drawing (lineup / pitcher select)
- `$02:E175`: X = $22 + $0500 (player copy in WRAM), writes glyph+$60 to tilemap buffer $7E:C000,y (bottom row) and
  mark+$60 to $BFC0,y (row above). Attribute byte from $28. BG3 (layer 2), chr base word $2000, map word $5800.
- BG3 font = VRAM tiles $60-$FF on these screens: kana, katakana, ゛゜, 回 防 本 km/h 両 左 右, digits, "namco".

## Screen text seen so far
- Menu titles (公式戦, 打順を決めて下さい, メニューを選んで下さい, モードを選んで下さい) are unique tiles on BG1/BG2:
  graphics text. Mode menu icons carry 公式戦 / 紅白戦 / オールスター / ドラフト.
- In-game panel: "1回オモテ", "防3.60", batting average "ホ6"(home runs), ストライク/ボール banners (sprites).
