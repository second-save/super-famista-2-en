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

## Name readers (WRAM rosters)
- In a game, the two teams' records are copied to WRAM `$7E:A100+` (team 1) and `$7E:B100+` (team 2), 32 bytes
  each, same layout as ROM (e.g. `$7E:A500` = ささおか). Roster region `$7E:A000-$BFFF`.
- Code that reads name bytes (watch.lua read log over boot -> lineup -> ~2 min of a COM game, work/nread):
  `$02:E1AE` (lineup/pitcher list, the `$02:E175` routine), `$02:DC94`, `$02:E2A5`, `$04:D74C-$D794`
  (unrolled 10-byte copy: in-game batter/pitcher panel). Not yet logged: substitution menu, draft, all-star,
  results, 2P mode. Re-run the read watch over those screens before hooking.

## Name engine (decided 2026-12-08)
- English names need up to 11 letters (Minamibuchi, Los Angeles) in a 5-cell (40 px) slot.
- Bigram tiles ruled out: the 504 names need 384 distinct 2-letter tiles, more than the free BG3 tile room.
- Plan: per-slot VWF. Store English names (index = player id) in expanded ROM; hook each name reader above to
  render the name with a ~4 px proportional font into 5 tiles reserved for that screen slot, DMA them through the
  game's NMI queue, and write those tile numbers into the tilemap (blank on the mark row).

## WRAM for our code
- Reset (`$00:8000`) zeroes `$7F:0000-$FFFF` and `$7E:0000-$1FFF`, `$7E:2800-$FFFF` (from the cleared bank $7F).
- Name engine work area: `$7E:3800-$3AFF`. Picked from 426 WRAM snapshots of the original (menus, draft, all-star,
  a 30000-frame COM game): always zero in `$7E:2E00-$3FFF` and `$7E:EF20-$FFFF`.
- Not `$7E:7D00-$7FFF` (the first choice): the field view keeps its 128-entry-wide BG2 map at `$7E:xx00` rows up to
  at least `$8400`, so engine variables there showed up as black/white blocks on the field (found 2026-12-08 with
  `tools/render_bg.py` on a ppudump: the BG2 map held queue words $4308 / $C606).
- The field view streams BG2 columns from that map through `$7E:2940-$29FF`.

## Graphics compression
- Tiles and tilemaps are LZ-compressed; decompressor `$04:C5A3` (JSL; A = source bank, Y = source address,
  X = dest address in bank DB). Format and a matching compressor: `tools/famlz.py` (selftest passes).
- Buffers `$7F:8000-$DFFF` / `$7E:C000-$EFFF` are then DMA'd to VRAM by the NMI DMA at `$00:86BC` (channel 0).
- `tools/lua/lzlog.lua` logs every decompressor call (source, dest, frame): run it over a route to list the
  blocks a screen loads. Boot -> 1P vs COM game: ~40 blocks in banks $0A-$1F (work/lz1/log.txt when re-run).
- Callers pass the source as immediates (`JSL $04C5A3` at 0x23E17, 0x23E24, ... many): repointing a block means
  patching its caller's LDA/LDY, so log the PC too before relocating.

## Screen text seen so far
- Main menu (メニューを選んで下さい): 公式戦, 紅白戦, オールスター, ドラフト panels; "入団決定" sign inside the draft art.
- Mode menu (モードを選んで下さい): panels already English (1P vs COM, 1P vs 2P, WATCH, OPTIONS).
- OPTIONS: ルールを設定して下さい; イニング数 [9回], エラー設定 [あり/なし], コールド [10点], ステレオ [なし]; EXIT.
- Title: katakana logo (to redraw as "Super Famista").
- Menu titles (公式戦, 打順を決めて下さい, メニューを選んで下さい, モードを選んで下さい) are unique tiles on BG1/BG2:
  graphics text. Mode menu icons carry 公式戦 / 紅白戦 / オールスター / ドラフト.
- In-game panel: "1回オモテ", "防3.60", batting average "ホ6"(home runs), ストライク/ボール banners (sprites).
