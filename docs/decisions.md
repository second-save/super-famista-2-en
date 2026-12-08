# Decisions

User rulings, with options and reasons. Read before asking the user anything.

## 2026-12-08 (project start)
- **Scope:** our own English translation of Super Famista 1-5 (SFC). Super Batter Up (the official US version of SF1,
  MLB-licensed) is ignored: no names, art or text taken from it.
- **Existing patches:** none found for any SFC Super Famista (searched RHDN, romhack.ing, GitHub). FlashPV/TheMajinZenki
  did the NES Famista '89/'90/'91; nothing reusable for SFC.
- **Player names:** full Hepburn romanization of the real player's surname (Hara, Kuwata, Ochiai). No abbreviations;
  a narrower font/VWF is engine work we take on. Rejected: abbreviations that fit the original 4-tile slots.
- **Title logo:** redrawn as "Super Famista N" in Latin letters, original style. Rejected: keep the Japanese logo.
- **Order:** one game at a time, 1 -> 5, carrying font, tools and glossary forward; each released when done.
- **Approval:** pre-approved: work through all phases, report when a game's patch is ready to playtest.
- **Defaults applied (skill):** full names and terms, no suffix glued on variables, release zip = BPS + README.

## 2026-12-09 (SF3)
- **Edit-team and scout names (SF3):** 5 characters of an 8x16 English font (games/sf3/editfont.py), translated
  and truncated like the original 5-kana names (さらぶれど -> Thoro, こうべぎゅ -> Kobe). Reason: these names are
  font codes the player can retype in TEAM EDIT; the 256-tile block has no room for both 18 image name slots and the
  scouting profile glyphs, and the originals are already truncated jokes. Rejected: runtime name-image engine
  (fill hooks at a dozen loaders, scouting list, SRAM bookkeeping). Real players keep full Hepburn names (images).
