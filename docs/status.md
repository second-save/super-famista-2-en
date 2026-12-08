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

## Next (SF1)
1. Remaining name readers: draft, all-star, end-of-game results, WATCH/2P, fielding-side relief/defense lists
   (`a9 05 85 3e bd 00 00` is the usual loop head: grep for it). Unhooked readers show a stray red tile ($E0)
   above a 1-glyph name. Bench header 代打 etc. are graphics.
2. Other kana still in the font range on some screens: watch for table-driven text like the substitution menu.
3. Graphics text survey + redraws via `tools/famlz.py` (title logo, main/mode menus, OPTIONS, banners
   ストライク/ボール/プレイボール, team-select, result screens). Settle mode names in glossary.md.
4. Debug tool, full QA tour, BPS release.
