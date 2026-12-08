# Status

Working on **Super Famista 1** (order 1 -> 5, docs/decisions.md). Phase 1 (recon) mostly done; names drafted.

## Done (2026-12-08)
- Repo set up: ROMs pinned, guard hook proven, pre-commit runs `tools/check.py`, shared Mesen smoke-boots all 5.
- No existing fan patch for any SFC Super Famista.
- SF1: player records extracted byte-exact (504 names, `tools/sf1_roster.py`); BG3 font table; graphics LZ
  codec (`tools/famlz.py`) and call logger (`tools/lua/lzlog.lua`); name readers found (docs/re/sf1.md).
- SF1 English names: `games/sf1/names.tsv` (504 rows; `check` column = unsure Namco characters and Bass/Fire Ext.).
  Rules in glossary.md. Romanizer `tools/romaji.py` (reuse for SF2-5).
- Name engine decided: per-slot VWF (bigram tiles need 384 tiles, too many). docs/re/sf1.md "Name engine".

## Next (SF1)
1. Engine spike: build pipeline (ca65/ld65 into an expanded 2 MB ROM, `tools/build_sf1.py`, romdiff check),
   identity build test first; then the VWF name renderer on the lineup routine `$02:E175`, cold-boot shot.
2. Log name readers on the remaining screens (substitution, draft, all-star, results) and hook each.
3. Graphics-text survey of every screen + LZ block per element (lzlog.lua), then redraws (title logo, menus,
   options, banners). Settle mode names in glossary.md (公式戦, 紅白戦).
4. Debug tool (phase 2): RAM pokes to jump to each mode/screen from cold boot.

## Open questions
- None for the user yet. Unsure names are marked `check` in names.tsv.
