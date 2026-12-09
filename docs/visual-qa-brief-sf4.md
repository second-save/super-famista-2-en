# Visual-QA reviewer brief - Super Famista 4 (SFC) English translation

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/sf4/verdicts/<chunk>.tsv`.
- Each sheet already holds the EN build (left) and the original JP ROM (right), at 2x. `glossary.md` has names.

## How to look
- Read each sheet whole first. Where text is small, zoom into it with
  `python3 -X utf8 $SKILL/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>.png` and read that
  (`SKILL=$(python3 tools/skill.py)`; scratch = your session scratchpad, never the repo).
- When something looks wrong, compare with the JP half of the same sheet. If the original shows the same thing, it
  is the game's own behaviour: `ok`, with a note.
- Zoom into every selection box, menu row and caption: a few pixels of misalignment don't show at sheet scale.

## Judge
An `issue` is any of:
- Japanese still visible (kana or kanji), except the standing non-bugs below;
- text overflowing a box, clipped by a frame, or running off screen;
- text off-centre where the original centres it;
- garbage tiles, wrong or missing glyphs, a strike or stray pixels across letters;
- broken line breaks: a word split mid-line, a one-word last line;
- an empty box where text belongs;
- a name that differs from `glossary.md`.

Standing non-bugs, `ok`:
- text still typing out, a box mid-fade or mid-scroll, a cursor caught mid-blink;
- a screen still loading, or the EN and JP halves at slightly different moments (demo, random plays);
- anything identical in the original's half;
- team logos on flags, caps and plates (the real teams' marks), and the namco logo;
- player names in small Latin capitals (the game's name images) and 1-3 letter codes (RO = right overhand,
  R / L / S hands, HR, E = ERA, STAM = stamina, IF/OF/IOF (infield / outfield / both), RB/LB/SB = bats right/left/switch, BA = batting average);
- Tryout name entry uses a Latin letter grid in place of the kana grid (different layout from JP is intended);
- the rookie list is empty on a fresh save (the JP one too);
- attract/demo stadium cards with Namco's own English spellings (SYACHIHOKO, UMAKA DOME): original art.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
