# Visual-QA reviewer brief - Super Famista 2 (SFC) English translation

You review contact sheets from a translated build's QA tour and give each one a verdict. Read-only on everything
except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/sf2/verdicts/<chunk>.tsv`.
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
- a screen still loading, or the EN and JP halves at slightly different moments (random draft collisions, demo);
- anything identical in the original's half;
- team logos on flags and caps (読売, 中日, 日本ハム, the hand-drawn team marks): real logos, kept as in SF1;
- the DRAFT menu picture's slanted 祝入団 banner (half-hidden art, checked and left);
- the hero keyboard's 8x16 font (Spleen) has rounded corners: its L's bottom bar meets the upright diagonally;
- names in the lineup / draft slots split over two lines when one line would be too tight;
- player names in small Latin capitals (the game's 8-px name font) and 2-letter team codes (YS, L, F...);
- the newspaper (news*) layout is English art redrawn in the original's style: judge legibility, not wording.

## Verdicts
Write your verdict file once you have read every sheet, one line per id in the chunk:
`id<TAB>ok|issue<TAB>what and where` (for an issue: which tile, which text, what is wrong).
Then return a short summary: counts, and the issues one per line.
