# Status

Working on **Super Famista 1** until its patch is playtestable (user: one game at a time, don't stop mid-game).

## Done
- Repo/tooling (2026-12-08): ROMs pinned, guard hook, `tools/check.py` pre-commit, shared Mesen via `MESEN=` env.
- SF1 recon: roster (`tools/sf1_roster.py`), font table, LZ codec (`tools/famlz.py`), lzlog/sitelog Lua probes.
- SF1 English names `games/sf1/names.tsv` (504) + font `tools/namefont.py` (all fit 40 px; preview
  `/usr/local/bin/python3 tools/namesheet.py OUT.png NAMES..` — Homebrew python3 has no Pillow).
- **Name engine works** (`games/sf1/asm/names.s`, `tools/build_sf1.py` -> build/sf1_en.sfc, 2 MB):
  pre-rendered 1bpp strips in bank $20, LRU pool of BG3 tiles $61-$C4, upload queue drained at the NMI tail
  ($00:85C5) with dedupe + 4-frame staleness. Hooks: pitcher list $02:E1A7, batting order $02:E29E,
  in-game panel $04:D748. Verified in cold boot: lineup, pitcher list, in-game panel clean.
  Gotchas found: main code pre-sets $2116 and channel 0 for the NMI DMA (upload last, save $4300-$4307);
  `abs,y` with Y >= $C000 and base $FFxx carries into bank $7F.

- Done since: inning label "TOP 1"/"BOT 1" (code immediates), panel "ERA"/"HR", substitution menu tables
  ($04:E57E/$E5AE: PINCH HITTER etc., `TABLES` in build_sf1.py), bench-list hook ($04:E7E5).
- BG3 font = LZ block 0x0BE822 (tile n at n*16), loaded once by 0x23EA6; build edits it (`edit_font`:
  $D5-$D7 左右両 -> L R S, $CC 本 -> HR, $C5/$C6 -> ERA), recompresses to $22:8000 and repoints the loader.

- Names everywhere via `site_generic` (all 14 `LDA #5/STA $3E` loops found by the build, table build/sites.inc,
  per-site chr override CHR_BY_SITE), `site_rom` ($02:FD02, draft list from ROM roster). NMI budget 6 strips
  (12 overran vblank), `fontfix` (font loader keeps live strips) + NMI self-heal (one slot re-uploaded per NMI
  while its tiles are still in the buffer): survives deferred font copies. Draft fully English (list, lottery).
- Graphics text: `games/sf1/gfx.py` (EDITS: block -> edit fn) + `tools/gfxtext.py` (erase glyph colours, draw
  Spleen 8x16 text, 4/8bpp) + `relocate()` in build (recompress to bank $22+, repoint every loader from
  `tools/lzcat.py`). Done: MENU/MODE SELECT headers + 4 menu labels (map edits in 0x0D0000), TEAM SELECT,
  title ovals (League/Exhibition/All-Star/Draft), PITCHER SELECT / BATTING ORDER (map 0x0DC291).
  Workflow per screen: play.py state -> ppudump -> `tools/vramsrc.py` (which block) -> `gfxtext.py rect/preview`.
  Map layouts are 4x4-cell chunks with per-map quirks: fit cell->offset from unique tiles (see gfx.py).
- Modes: 公式戦 League, 紅白戦 Exhibition, オールスター All-Star, ドラフト Draft (glossary).

- Done 2026-12-08 (later): draft round banner + lottery header (hall block 0x0E0000, metatiles 0x0D86A1),
  umpire banners (BG3 sheet 0x0EF202 + tables $04:D24E/$04:D9E6, `tools/banners_sf1.py` renders them),
  PLAY BALL/CHANGE/GAME SET (0x0A9A67: the game shows only the sprites the Japanese covered, `CALL_W`),
  scoreboard stats header (sprite sheet 0x08AE43), substitution headers (block 0x0C887E + raw metatiles
  $19:93BC, `gfx.ROM_EDITS`). Name engine: lzhook ($04:C5A3) turns self-heal off after any LZ load (it wrote
  into mode-4 8bpp tiles on the lottery); queue entries carry their buffer cell + tile and are dropped once
  the screen changed. Cold-boot helpers: `tools/play_sf1.sh draft DIR`, `tools/route_cut.py` (replay a
  route to frame N + more input), routes in work/play/d9/route.txt (draft -> game).
- Map tricks: many screens build BG maps from 4x4 metatiles ($04:F38C: index list [$38], defs [$3C], +$36).

- Done 2026-12-08 (later still): title logo, SIGNED sign, PASSWORD button, stadium select, OPTIONS (metatiles
  $17:F123), All-Star mode (names via the three `$60`-counter loops, headers, 9 position plates with full-width
  DMA frames at $00:D8F4.., roster tags P..RF re-mapped in metatiles $18:EF8E, BENCH ARMS / BENCH BATS plates,
  "Choose a team"), at-bat result badges (block 0x0BF403), 票 blanked. Name engine WRAM moved to $7E:3800
  (docs/re/sf1.md "WRAM for our code"). Tools: `tools/render_bg.py` (draw one BG layer from a ppudump),
  `tools/find_frames.py` (shots with a colour in a rect), `tools/lua/execlog.lua`, `tools/lua/metalog.lua`.
- Checked and left: scoreboard clock art (tiny, same in the original), password entry (digits only).

## Next (SF1)
1. **Post-game newspaper** (next big piece; WATCH session work/play/w1 states 0039/0040, `tools/render_m7.py`
   renders the whole page from a ppudump). It is a Mode 7 page (128x128 map, 8bpp, 234 of 256 tiles used, kana
   glyphs are Mode 7 tiles). Japanese on it:
   - masthead なむこっとすぽーつ;
   - headline banner Dチーム快勝!!! (find all result variants);
   - W/L/HR rows 勝/敗/本 with vertical names;
   - photo caption 「よろこびの せんしゅたち」 and manager quote かんとく「まあ ざっと こんなもんだな」 (find the
     strings and their variants);
   - team totals header 打 安 打率 本 振 四 盗 併 失, "Cチーム", stadium どーむ, game time 22分;
   - box scores: positions 遊/右/中…, 打安本四失 / 回安本振点, names.
   Names show only the id byte, so these are more unhooked name loops. First get an original-ROM newspaper
   (work/npo run did not reach it within route+30000 frames) to see the original name layout, then decide the
   approach: replace kana glyph tiles with a Latin font and re-encode strings; name width is the hard part.
   Also: before that, the 野球ニュース ("Baseball News") logo on the screen before the newspaper.
2. Lottery 当 marker, 1P vs 2P, team logos with kanji (keep: logos). Re-check the field view from a cold boot
   (a mixed old-state/new-ROM session showed garbage; cold-boot runs after the WRAM move were clean).
2. Unvisited sites: 0x148b9 ($C250) and the bank-5 variant at 0x2C223.
3. Debug tool, full QA tour, BPS release.
