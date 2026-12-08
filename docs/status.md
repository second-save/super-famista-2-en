# Status

Working on **Super Famista 1** (order 1 -> 5, docs/decisions.md). Phase 1 (recon) about half done.

## Done (2026-12-08)
- Repo set up: ROMs pinned, guard hook proven, pre-commit runs `tools/check.py`, shared Mesen smoke-boots all 5.
- No existing fan patch for any SFC Super Famista.
- SF1: player records found and extracted byte-exact (504 names, `tools/sf1_roster.py`); BG3 font table;
  name draw routine `$02:E175`; graphics LZ decompressor found and codec written (`tools/famlz.py`);
  decompressor call logger `tools/lua/lzlog.lua`. Details: docs/re/sf1.md.
- SF2-5 use a different name encoding (Ochiai's SF1 bytes not found): recon each when its turn comes.

## Next (SF1)
1. Finish the graphics-text survey: tour every screen (all four modes, draft, all-star, in-game banners, results,
   game over / pennant end, team select logos) with `work/play` sessions; list each Japanese element in
   docs/re/sf1.md with the LZ block (lzlog.lua) that holds it.
2. Find the other text: team names (中日 etc. in the lineup box), in-game panel labels (回オモテ/ウラ, 防, 本),
   banners (ストライク, ボール, プレイボール: sprites?), any string tables. Search code for LDA #tile chains.
3. Find every routine that draws a player name (lineup `$02:E175`, in-game panel, substitutions, draft, results).
4. Decide the name engine (decision for docs/decisions.md): names need up to ~10 letters in 5 cells (40 px).
   Options: per-slot VWF render hooked into each draw site, or 2-letters-per-tile bigram tiles chosen from the
   actual English names (16-bit cell code = tile). Measure the distinct bigram count once names are romanized.
5. Debug tool (phase 2): RAM pokes to jump to each mode/screen from cold boot.

## Open questions
- None for the user yet.
