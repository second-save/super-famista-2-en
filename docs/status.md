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

## Next (SF1)
1. Graphics text left: draft headers (指名選手を選んで下さい, 封筒を選んで下さい, 第N巡を開始します; block
   0x0E0000?), lottery 当, menu picture sign 入団決定, in-game banners (block 0x0A9A67 プレイボール/チェンジ/
   ゲームセット; ストライク/ボール/アウト/ファウル etc. elsewhere), bench header 代打, title logo (0x0F3DFD /
   0x0F29CA), OPTIONS screen, results / all-star screens, team logos with kanji (keep: logos).
2. Unvisited: all-star mode, WATCH, 2P, options, end-of-game results; site 0x148b9 ($C250) and the bank-5
   variant at 0x2C223 (unknown screens).
3. Debug tool, full QA tour, BPS release.
