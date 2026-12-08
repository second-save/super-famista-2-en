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

## Next (SF1)
1. In-game labels on pool tiles must move to ASCII: inning "NN回オモテ/ウラ" built in code at $04:D491
   (patch immediates/STA operands -> "TOP 1"/"BOT 1"; ASCII tiles $20-$5F in-game, uppercase only).
   "ホ" (HR) in the batter line and other table-driven labels: find their writers (watch the $7E:C000 buffer).
   `tools/codetext.py` lists code-built labels (only a few in SF1).
2. Remaining name readers: substitution menu, draft, all-star, end-of-game results, WATCH/2P. Unhooked readers
   show a stray red tile ($E0) above a 1-glyph name: easy to spot.
3. Graphics text survey + redraws via `tools/famlz.py` (title logo, main/mode menus, OPTIONS, banners
   ストライク/ボール/プレイボール, team-select, result screens). Settle mode names in glossary.md.
4. Debug tool, full QA tour, BPS release.
