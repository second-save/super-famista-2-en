# Super Famista 5 (SFC, 1996) recon

LoROM FastROM, 2.5 MB (header size $0C, SRAM $03 = 8 KB). Title bytes `ｽｰﾊﾟｰ ﾌｧﾐｽﾀ 5` ($7FCC = '5').
Free $FF/$00 runs are small (largest 0x4BEB at 0x1B415): the build pads the ROM to 3 MB and uses 0x280000+
(banks $D0-$DF) for blocks that grow.

## Graphics compression
- Same LZ format and decompressor as SF4 (`$87:804F`, `tools/famlz.py`); `tools/lzcat.py` handles SF5 (`sf45`).
  272 immediate loader sites + ~44 table-driven ones (`LDA table,x / TAY / LDA table+2,x`, e.g. $87:83AE, $89:D5F4..).
  Only 4 of SF4's blocks are byte-identical in SF5 (the in-game HUD font 0x146A9D = SF5 0x1433F6).

## Player names (`tools/sf5_names.py`, games/sf5/names.tsv)
- 40x16 2bpp images, fill 1 + outline 3 as SF4, 23 per LZ block (3680 bytes).
- Loader `$87:9C3A`: 15 blocks to `$7F:1000 + $1000 * i` (12 pro teams, Namco stars (12), US cities (13),
  foreign all-stars (14)); when team id `$0400` is $1C-$23 it loads the OB blocks instead (`$87:9F11`: 4 blocks,
  our 15-18). `$87:A407` reloads blocks 0-13 (same sources; the build repoints both).
- Record expander `$87:A4C3`: 23 records of 16 bytes at [$00]; image = `$7F:1000 + byte0 << 11 + byte1 * 160`,
  copied to `$87:A52E[byte1]`.

## Dialogue engine (Dream FA owner, `$86:F167`)
- Script bytes at [$3A],y ($3A/$3C pointer, $3E index). < $F0: BG3 font code c -> map words c (top) and c + $10
  (bottom), one 8x16 cell. Controls (index = $FF - code, table `$86:F199`): FF end/wait, FE newline (+$C0 = 3 map
  rows), FD, FC xx xx = set map position, FB = next code is a 16x16 glyph (2 cells), FA = clear box, F9 nn = box
  layout nn (table `$86:F20D`), F8, F7-F4 (pictures/expressions, args).
- Pointer tables (24-bit): `$86:D41A` (4), `$86:D561` (4), `$86:EC8F` (11: intro $86:F309..); direct `LDA #$DBxx`
  scripts at $86:DB36/DB47/DB5A/DB6B. Scripts seen so far all in bank $86 ($86:DAAB-$86:F7xx).
- Font: per-scene BG3 sheet (2bpp, VRAM $1000 word, 512 tiles = 16 x 16 cells of 8x16): hiragana, then the
  katakana / kanji / digits the scene uses. Intro sheet = LZ 0x24A6A5.

- Controls (handlers at the table): FF = wait for a button (state 6), FE = newline (+$C0 bytes = 3 map rows),
  FD = end of script (state 8), FC xx xx = cursor, FB c = 16x16 glyph, FA = clear the whole $7E:9000 map and reset
  the cursor to the layout's box start, F9 n = layout (box start table `$86:F20D`: 0, $246, $288, $246, $262),
  F4 n = picture, F3 = clear from the box start. Boxes: 16 cells x 3 lines (layout 4: 12 cells), the negotiation
  replies 8 cells x 2.
- Entry points: tables `$86:D41A` (3) and `$86:D561` (4) = replies; `$86:EC8F` (11) = owner scripts; `LDA #$DBxx`
  replies at file 0x35606, 0x355D4, 0x3564F, 0x35752 (bank fixed by code).

## FA word-string engine `$8A:A04D`
- [$88] = list of BG3 map words (one 8x16 cell: tile w and w+$10); FFFF end, FFFE pos = cursor, FFFD toggles 16x16
  cells (w, w+1, w+$10, w+$11). Writes $7E:9000. 26 callers (bank $86 strings: bonus awards $86:BE34-$86:BF3C,
  save slots $86:E5FA/E606/E610, ...). FA text sheet LZ 0x251FFD (bonus award names, 人点×=, P, 億千万円, positions
  内外野手 ..., save-slot labels).

## Newspaper (post-game, `games/sf5/paper.py`)
- BG2 (4bpp, VRAM 0x8000): tiles LZ $C5:E70C (235 tiles; `$8A:CCB0` DMAs a fixed 0x2000, so $EB-$FF can be appended),
  4x4 metatile defs LZ $CC:8000 (newspaper = left 32 columns, box score = right). BG3 2bpp box-score font LZ $CC:E62A
  (16x16 glyph c = c, c+1 / c+16, c+17: $60 勝 $62 敗 $64 S $66-$6E 投捕一二三 $80-$88 遊左中右指 $A2 打 $A4 走).
- Headline sprites: metasprite lists in bank $8A (`$89:C504`: count, then y, x, tile, size $AAAA = 32x32). OAM order
  = list order, the first sprite wins where they overlap (the hidden ones show through transparent pixels).
  Top word $F008 & $0F: blocks $89:D814 (3-byte), DMA lists $8A:D083 + [$8A:D12D + 2k] (src, VRAM, size; FFFF end),
  metasprite [$8A:D14D + 2k], OBJ $60-$BF; V打/Vアーチ share the V, 2/3ラン and 3/4/5タコ their suffix.
  Bottom word + side column $F096 & 7: block $89:D757 [k >> 1], page k & 1 (0x1000), metasprite [$8A:D03D + 2k],
  OBJ $100+. Cheer phrase 決めた!/ズバリ!/監督: LZ $CB:E8E7 page 0x400, metasprite $8A:8876, OBJ $E0.

## RAM (game)
- $7E:0404/0406 = runs (visitors/home; `$88:F2F8 INC $0404,x`, x = $05F4 = batting team 0/2), line score words
  $7E:0580 (visitors) / $7E:07BE (home), $FFFF = not played; $7E:0410 = outs. Poking $0404 = 30 then $0410 = 3 in
  the bottom half ends a game won: the FA post-game screens (newspaper, box score, START -> bonus, negotiation).

## Screens seen (work/sf5/m)
- Menu メニュー選択 + 8 labels: 1戦勝負 夢のFA オールスター OBに挑戦 リーグ戦 マルチプレイ 選手エディタ オプション.
- Dream FA (夢のFA): 3 save slots はじめからやる / データを消す, owner intro (めざせ夢のチーム sign, 11 boxes),
  team select (チーム選択, 先攻/後攻, DH無), stadium select 球場選択 with vertical name plates (12).
