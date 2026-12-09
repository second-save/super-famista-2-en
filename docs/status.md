# Status

Working on **Super Famista 5** (started 2026-12-09, user: "go for sf5"; SF1-SF4 v1.0 are out). One game at a time,
don't stop mid-game. SF5 state is in the "SF5" section at the end; earlier games' history above it.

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

- Done 2026-12-08 (newspaper): post-game newspaper in English (`games/sf1/paper.py`, names.s `m7_*`,
  docs/re/sf1.md "Post-game newspaper"): masthead, labels, AVG/min/Team, positions, 37 quote/caption/password
  lines as 10-tile images DMA'd into freed kana tiles, headline ribbon (5 result images, `m7_banner`), names /
  stadium / manager as OBJ sprites (shadow OAM at $7E:3C00, re-applied after the sprite engine $03:8219; hidden
  while zoomed/rotated; page px -> screen = p - scroll). 野球ニュース logo -> BASEBALL NEWS (sprites, block
  0x08D605), lottery 当 badge -> WIN (block 0x08A883). 1P vs 2P: same screens as 1P vs COM (P2 input not
  scriptable). Tools: render_oam.py (sprites from a ppudump), render_m7chr.py, m7text.py, lua/peek.lua.

## SF1 state (2026-12-08): v1.0 released
- Published: https://github.com/second-save/super-famista-en (public), release tag `sf1-v1.0` (zip from
  `tools/release.py sf1 1.0`; patch SHA-1 a05d5e60...). README media in docs/media (shots from the scene tool,
  GIF via tools/make_gif.py). Later games: tag `sfN-vX.Y` in the same repo.
- Visual QA gate: work/qa (17 scene shots, one subagent, all ok; scoreboard digit glitch = mid-animation frame,
  identical to JP 120 frames later).
- Debug tool `tools/debug/sf1_scene.sh` (19 scenes from cold boot; work/scenes/_all has the last shots, all
  English, field view clean in the 1-inning WATCH game). Visual review was done in-session, not with qa_gate
  manifests / subagents.
- Open: name site 0x148b9 ($02:C61C draws the player team's lineup to BG $5800 with marks; hooked by
  site_generic, screen not found: not on the 1P vs COM start or WATCH). 10 names marked `check` in names.tsv.

## Next (SF1)
- User playtest feedback on SF1.

Newspaper variants checked 2026-12-08 from work/news/news.mss (news screen, cold-boot route work/npo/route.txt
cut at 97850) with `tools/lua/dpforce.lua`: loss page (AT=0x05C295 OFF=0x1E VAL=1; 1-player page handler
$05:B2FD, hooked at $05:B313), WINS BIG (AT=0x05B852 OFF=0x1C), WINS TITLE (ABS OFF=0x2692 VAL=0x0D),
password label + season record line 37 "0W0L" (ABS AT=0x05BFCC OFF=0x2802 VAL=0). Manager names: dead code.
Not seen: IS CRUSHED (loss + big margin needs two forces; same selection code as the others).

## SF2
- Recon (2026-12-08): docs/re/sf2.md. LZ same as SF1 (`$04:8E7C`). Roster 500 x 32 at 0x27E40
  (`tools/sf2_roster.py`). Names are 40x16 bitmaps per record filled by one routine (`$02:ED7C`): kanji images
  for real players, 8x16 kana font for joke teams.
- DONE names: games/sf2/names.tsv (486, kanji read off the images: the stored reading tails are stale), records
  tagged (byte2 = k, byte3 = $E0|bank), hook `$02:ED86` -> games/sf2/asm/names.s copies a 40x16 image
  (`namefont.render16`, two lines when too wide). `python3 -X utf8 tools/build_sf2.py` -> build/sf2_en.sfc.
  Verified: pitcher select + in-game panel English. `check` rows in names.tsv = unsure readings.
- DONE font text (hero mode きみがヒーロー!): games/sf2/text.py: Spleen ASCII over font codes $00-$BC
  (block `$1D:CB79`, relocated), charmap byte = ASCII, games/sf2/strings.tsv (20) + questions.tsv (100, wrapped
  22/23/23, answers 18; tests/test_sf2_text.py checks fits). Seen in game: headers, questions 1 and 3.
- DONE name entry + hero password: games/sf2/namegrid.py. Two pages hold all 94 printable ASCII; ゛/゜ keys are
  ´/¨ (letter + key = marked letter, text.MARKED, glyphs at codes $BE-$144 in both font blocks). The password
  needs 162 symbols = 94 ASCII + 68 marked letters; tests/test_sf2_namegrid.py checks the round trip. Verified:
  hero "Ḱ" -> password EEMRhGG -> Load hero 1 restores it (same stats). Team name images: table $00:E8D5.
- DONE 2026-12-09 hero mode graphics: type cards (gfx.type_cards, Meta.own = private metatile copy), profile
  labels Born/Throws/Bats/Color + MM/DD + quiz "Q" (gfx.profile_labels, chained after namegrid on block
  0x0C5A1C), profile values as words in the hero font (asm prof1/prof2, data text.PROF_DATA $23:F000, hooks
  $02:DC57/$02:DCE0) with a wider cursor on value rows ($03:ED2D -> prof_cursor, metasprite $00:FD00), stats
  sheet pitcher + batter (gfx.hero_sheet: fresh tiles 231+, the game DMAs 512), replace list positions/SP/RP
  (BG3 block 0x0770DD), signing banner "Welcome aboard!". The BG3 block loads at type select: test from a
  state before it (work/sf2/p1/0005.mss).
- THEN graphics text, as SF1: title logo, menu header + 6 panel labels (公式戦 きみがヒーロー! オールスター
  ドラフト パスワード), OPTIONS labels/values (block 0x0DF17D), team/stadium/pitcher select headers, 先/後,
  stadium names, hero type cards (めざせ!エース!/4番!!), basic-data kanji (誕生日 利き腕 打席 好きな色),
  in-game 本/打点/防, banners (ストライク アウト チェンジ ...), then all-star, draft, password, results.
- DONE graphics (games/sf2/gfx.py, `edits()` -> build): menu/mode headers + 5 panel labels, OPTIONS labels and
  sprite values, team select (header, AWAY/HOME, 18 captions), stadium select (8bpp header, 3 name panels),
  pitcher select header, mode plates LEAGUE / HERO MODE / DRAFT (sprite block 0x071A41; OPTIONS already EN).
  Screenshot helpers in the session scratchpad (menushot/optshot/teamshot/stadshot.sh): rebuild them from
  `tools/play.py` routes if lost (title: start, start*10, up, a = league team select).
- DONE in-game (gfx.py GAME_CODE / game_panels): TOP/BOT, HR/RBI/ERA panels (ERA right half = 回's tile $CA),
  L/R/S hands (pitcher list sheet 0x0E0000, bench sheet 0x0F9F90), scoreboard header (sprites 0x07E3F5),
  batting order header (same tile pool as the pitcher header: 32x64 map), umpire banners (tools/umpire.py, shared
  with SF1), substitution menus/headers (tools/bench.py, shared), relief-list ERA stub at $01:FDC4.
  SF2 has no CHANGE banner. Fast game end: `--script tools/lua/dpforce.lua --var AT=0x01BE3E --var ABS=1
  --var OFF=0x2896 --var VAL=12 --mash 30 --mash-key a` (inning forced to 12); states in work/sf2/end/s*.mss.
- DONE 2026-12-09 post-game newspaper (games/sf2/paper.py, docs/re/sf2.md "Post-game newspaper"): page labels,
  masthead, ad, fortune box, comic title + 6 comic strips, 12 captions, 24 manager quotes (routine rewritten:
  4 x 8 cells), 18 manager names (12 cells), NONE, stadium names, MIN/FANS, 6 sprite headlines, 4 shouts,
  NAMSPO. Data in bank $3F (build asserts LZ relocation stays below). Checked in the emulator on one result
  (SO CLOSE!/shout 3/comic 1); the other variants only in previews (scratchpad sprprev.py, comprev.py).
  Page shots: `work/sf2/eend` route (scratchpad papershot.sh: toend.route + dpforce) then scroll 200 frames.
- DONE title logo (tools/make_logo_sf2.py -> games/sf2/logo.bin, tiling shared in tools/logo.py), umpire calls
  PLAY BALL / CHANGE / GAME SET (tools/calls.py, shared with SF1).
- DONE 2026-12-09 all-star: TEAM SELECT + ALL-STAR plate (8bpp, appended tiles), fan vote / manager picks /
  RESULTS headers (two idx lists: $1F:BF58 and $1F:BFD8 redraw the map), LEFT, position plates, 票 blanked.
- DONE 2026-12-09 draft: candidate names in 4 views (asm draft_view macro + draft_name4: list $02:BC0A, pick
  $02:BF05, lottery panel $02:BD4B, signed result $02:C0D7) queue the 160-byte name image on the NMI DMA queue
  ($0E00, 10-byte entries, end $0120) into BG3 tiles $346 + 10*slot (font codes $146-$1BB, free); chr base per
  screen ($2000 list/result, $3000 lottery). LIST_SHEET codes: positions "[P2]" "[1B]", L/R, 投 -> '/', 打 blank,
  評価 -> Rank. Captions (sprite sheet 0x070E2F), ROUND n BEGINS., Choose an envelope. (raw defs $1E:C52A), WIN
  card (0x07ADC9), You signed this player. Gotcha: ca65 turns `lda $0002,x` into dp,x = bank 0 ($4000+ = I/O):
  write `a:$0002,x`.
- DONE 2026-12-09 scoreboard inning numbers 1-10: mode-7 chr per stadium (record $00:E572 -> +$4C pointer),
  stadium 0 tiles in place, Rokkosan remapped (mode-7 metatile expander $04:97B7, raw defs), America already
  had digits. Tests must start before stadium select (the record is copied to $7E:2D00 there).
- DONE 2026-12-09 1P vs 2P cheer signs 楽勝/不敗 -> GO / #1 (gfx.SIGNS, MENU_TILES; the right sign's frame is on
  its left). Checked and left: DRAFT menu picture's slanted 祝入団 banner (half-hidden art). No work needed:
  password screen (digits; its menu was already EN), team select bottom row (logos), standings (SF2 has none:
  hero mode is one game -> newspaper -> title).
- QA tooling: `tools/debug/sf2_scene.sh SCENE|all OUT [ROM]` (cold boot to 30 scenes, savestate in each),
  `tools/debug/sheet_sf2.py DIR` (contact sheet), `tools/debug/tour_sf2.py` (EN|JP sheets -> work/qa/sf2/tour),
  gate manifest work/qa/sf2/manifest.tsv, reviewer brief docs/visual-qa-brief-sf2.md. release.py runs the gate.
- DONE 2026-12-09 visual QA: 32 EN|JP sheets, 3 reviewers + 2 re-checks, gate passes. Fixed: MENU/MODE header
  colours, stadium header shadow leftovers, HERO MODE plate stroke, ROUND n BEGINS. centred (digit object record
  $00:98A2 x), names split over 2 lines instead of squeezed (namefont.lines16).
- RELEASE BUILT (not published): dist/sf2/Super_Famista_2_EN_v1.0.zip, patched CRC32 FA00DE9B SHA-1 73fd5e61...
- PUBLISHED 2026-12-09: own repo second-save/super-famista-2-en (remote `sf2`, same history as origin), release
  tag sf2-v1.0 with zip + bps. README.md links each game's release repo. NEXT: SF3.
- Play sessions: work/sf2/m (menu/options), work/sf2/h (hero mode to question 4), work/sf2/en1 (pitcher select),
  work/sf2/sg (stadium -> pitcher select).

## SF3
- Recon (2026-12-09): docs/re/sf3.md (LZ `$01:804F`, team records, name image table `$01:83BC`, edit teams in SRAM,
  screens surveyed). Play sessions: work/sf3/s0 (vs COM to the first pitch), work/sf3/k (edit teams As vs Kattbass to
  pitcher select), work/sf3/te (TEAM EDIT: rename grid, scouting), work/sf3/m (score book pages, options, league).
- DONE kanji-team names: games/sf3/names.tsv (234; 156 copied from SF2 by identical image, 78 read; `check` = unsure),
  `tools/sf3_names.py draft|sheet`, `python3 -X utf8 tools/build_sf3.py` -> build/sf3_en.sfc (2 MB, team blocks
  re-rendered + repointed). Verified: batting order screen English.
- DONE edit-team names: games/sf3/editfont.py (English 8x16 Spleen + drop shadow over kana codes $00-$9E of LZ
  $99:E90F, rewritten in place: it must not grow), games/sf3/edit_names.tsv (3 teams x 18 + 161 scouting pool, 5 chars,
  decisions.md). The rename grid shows codes in order: no code change. Verified: pitcher select, rename list.
  Emulator runs need a fresh save: `--sav work/sf3/blank.srm` (8 KB of $FF; an all-zero SRAM passes the game's check
  with blank teams). Never let Mesen keep Saves/sf3_en.srm between builds (it holds the old defaults).
- DONE graphics text (games/sf3/gfx.py, probes: `PROBE=1 tools/debug/sf3_scene.sh SCENE DIR ROM` logs LZ loads
  of both decompressors + metatile maps + a ppudump; tools/rectsrc.py finds a rect's tile source): headers MENU /
  TEAM / STADIUM / PITCHER SELECT, BATTING ORDER; team plates; AWAY/HOME, DH ON/NO DH; stadium names (YUMMY DOME,
  HARBORSIDE); hand marks R/L/S/U; HUD HR, RBI, ERA (code: digits one cell right), inning TOP/BOT.
- DONE (2026-12-09, later): umpire banners (strings in $04:F700), substitution menu items, EDIT TEAM SELECT, edit
  mode (buttons, plates, roster S/C/B, PLAYER/REGION SELECT, RESET prompt, growth grid), scouting profile (16x16
  glyphs in the edit font block, shared 打/率 sites repointed to spare glyphs; prefecture table moved to $05:EF10,
  9 letters), score book (6 index lists from $1E:BEAE over defs 0x0EA25A; title plates in OBJ sheets 0x0CD091 /
  0x0CF532). Pattern for metatile screens: `relabel` + `label_only_tiles` over every index list sharing the defs;
  `tools/metafind.py` finds an index list from a ppudump.
- DONE options, league intro / setup / standings / head to head / team stats (gfx.py).
- DONE post-game newspaper (games/sf3/paper.py; docs/re/sf3.md "Post-game newspaper"): names (2 more 3-byte team
  tables repointed), BG1 page labels, BG3 captions / 120 quotes (mark rows used as lines) / stadium names in place,
  headline sprites (team glyphs -> initials, 7 phrases). State: work/sf3/b1g/end.mss = GAME SET, then
  `60 -;6 start;330 -` opens the paper (left page; `left` scrolls to the masthead page).
- DONE newspaper comic 野球くん2 -> BALL KID 2 (games/sf3/comics.py: 18 strips, tables $03:CC2E tiles / $03:CCE2
  defs / $03:CD18 index; edited as 56x192 pictures, changed cells re-tiled, grown defs placed via gfx.BLOBS).
  Preview: `comics.preview(built_rom_bytes, png)`. 祝 banner (strip 17) filled plain blue.
- DONE title logo SUPER / FAMISTA / 3 + intro silhouette (tools/make_logo_sf3.py -> logo.bin, league_logo.bin;
  silhouette = tiles $9D:FCCE, defs $8E:FE88, index $1F:C2E0), league logo NAMCOT LEAGUE, relief list ERA (stub
  $04:FFF0; the pause/relief menu uses HAND_SHEET's font copy, the in-game font has a 2nd loader at $03:BBC0).
  vs 2P team select checked (team logos kept, as SF2).
- DONE 2026-12-09 QA tour: `tools/debug/sf3_scene.sh all work/qa/sf3/runs[_jp]` (38 scenes) + newspaper shots
  from work/sf3/b1g/end.mss, `tools/debug/tour_sf2.py sf3` -> 40 EN|JP sheets, all ok (verdicts by the main session,
  no reviewer agents), gate passes. `BT` on the batting-side sub menu is the original's own Latin.
- DONE release build: `python3 -X utf8 tools/release.py sf3 1.0` -> dist/sf3/Super_Famista_3_EN_v1.0.{bps,zip}
  (base B933D0EE -> 2F32BE32), games/sf3/README.txt.
- PUBLISHED 2026-12-09: own repo second-save/super-famista-3-en (remote `sf3`, same history; push main to origin,
  sf2 and sf3), release tag sf3-v1.0 with zip + bps. README.md has an SF3 section. NEXT: SF4.

## SF4
- Recon (2026-12-09): docs/re/sf4.md (LZ `$87:804F`, name images, text engines `$87:BAC0`/`BAEA`/`BA6A`, screens).
  Play sessions: work/sf4/m (vs COM to the first pitch), t (Tryout: name entry, profile, events), L (league), A
  (all-star), O (options). Fresh save: `--sav work/sf4/blank.srm` (8 KB of $FF).
- DONE names: games/sf4/names.tsv (341: 126 by glyph shape from SF2/SF3, 215 read; `check` = unsure),
  `tools/sf4_names.py draft|sheet`, `python3 -X utf8 tools/build_sf4.py` -> build/sf4_en.sfc (blocks in place, outlined
  render16). Verified: pitcher select English.
- Debug tool: `tools/debug/sf4_scene.sh SCENE|all OUT [ROM]` (19 scenes; tryrun/trythrow routes unverified);
  `STR=1` logs string calls (tools/lua/strlog4.lua) + PPU dumps -> `/usr/local/bin/python3 tools/strsheet4.py DIR OUT.png`
  draws each logged string from its VRAM; `tools/vramsrc.py DUMP.vram.bin work/sf4/lzall` finds its sheet block.
- DONE first strings (games/sf4/text.py HEADERS): pitcher select / batting order headers (sheet 0x169EB3). Method:
  character cells, each letter = 2 tiles from the pool of the Japanese strings' tiles, Spleen 8x16 + drop shadow,
  strings rewritten in place (centred, sheet's blank tile). Only ~60 of 446 string sites are hit on the vs COM path:
  most ($85: 246, $84: 129) belong to Tryout / league / all-star screens not yet logged.
- Plan for strings that must grow: move them to bank $BF (free 32 KB) via a wrapper in bank $87 per engine
  (`STA $88; STX $8C; PHY; LDX #$00BF; STX $8A; JMP body` with body $BACB / $BAF5 / $BA75), patch LDA + JSL.
- String logging so far (STR=1 runs in work/sf4/scenes/*): tryout event table logs only 4 strings (its bubbles are
  `$87:BA6A` word strings); leaguestand 1, allstar 0. The 246 bank-$85 / 129 bank-$84 BAC0 sites are still unplaced:
  next, list callers per routine (static) and reach their screens (league menus, records, rookie list, tryout results).
- DONE graphics (games/sf4/gfx.py), all verified in the emulator: menu header + 6 panel labels; mode select header +
  ROOKIE LIST; team select header + 18 team name plates (LZ 0x102634); stadium select: header (BG3), 12 name sprite
  plates (LZ 0x0CF12E, namefont), description box (font LZ 0x129800 redrawn, 12 records at 0x1FB62, template cells
  in the header's metatile defs). Resumable LZ loaders (`$83:A6EB`, lzcat.sites4b) are repointed by the build.
  Stadium descriptions: only SHACHIHOKO seen on screen.
- DONE (verified): pitcher list/bar (common BG3 font 0x16B517 cells: RO/RS/LO, E, STAM, HR), in-game HUD (font
  0x146A9D: HR, RBI, ER, inning arrows), options (labels + value sprites 0x0DE350), scoreboard card (stadium plates
  0x1735BE, banners 0x14A1C0), all-star EAST/WEST (0x08DD72), league title menu + league font strings (text.py
  LEAGUE_STRINGS, font 0x12AFC2 has A-Z: strings rewritten in place).
- DONE 2026-12-09 league (verified): settings (TEAMS, EACH (GMS), INNS, DH, PLAYER/MGR/HOME PARK), standings
  (G W L PCT GB), team stats (R RA AVG ERA HR SB), player stats heads (AB AVG HR RBI SB, LABELS on 0x190A62) and
  titles (text.py LEAGUE_STRINGS: TEAM STATS, TOTAL, TEAM PITCH, HITTERS, PITCHERS).
- DONE 2026-12-09 kana font 0x143F95 redrawn Latin (games/sf4/kana.py ENGLISH: code c = A-Z . , ' - & 0-9 ! ? : /
  a-z ( ) + # $ % ; < >; name entry grid follows code order). Re-encoded: manager names (0x28C7D, 3 chars), stadium
  kana (0x25DD4 / 0x25FD4, 6 chars), DH なし/あり -> NO/ON, らいばる -> RIVAL.
- DONE 2026-12-09 Tryout: coach bubbles (kana.BUBBLES, 14 lines, `$87:BA6A` word strings in place, {A}/{B} pad
  icons), BG1 labels of the 4 Tryout screens (LABELS: tiles 0x0E8000, defs 0x175BB8, index $B3:EE00..EF80: name and
  profile prompts, profile labels, event table RUN ARM BAT HR FLD PTCH SUM, result bubble + "Sign with us? (save)"),
  profile/result kanji (gfx.TRY_SLOTS/TRY_TINY on LZ 0x13C7DD, position table $85:ADF8 -> MGR P C 1B..OF, result
  card immediates TRY_IMM). Verified: name entry, profile (all positions, pitcher RO / R), event table, bubble 1.
  NOT seen: result screen / result card (needs a full Tryout run), the other 6 bubbles on screen.
- DONE 2026-12-09 (verified): Tryout event HUD (gfx.TRY_HUD_WORDS on LZ 0x16BC69: TIME, ANG., HITS, "1)" "2)"
  "3)" for 投/打, BALL for 球目); rookie list font + strings (gfx.ROOKIE_*, LZ 0x170DA7: ROOKIE LIST, EXIT seen;
  DELETE ONE PLAYER., ACTIVE, BENCHED, DROP, DO NOTHING need a rookie to show); league icons (gfx.LEAGUE_ICONS, OBJ
  LZ 0x0F8DE7: SET STD VS TM PLR, top-30 keys AVG HR RBI SB / ERA W SV K, PIT/HIT); title logo
  (tools/make_logo_sf4.py -> games/sf4/logo.bin, force-added like sf1/sf3; gfx.title_logo: BG1 LZ 0x0D563E with
  the map hardcoded, OBJ LZ 0x0E11B4). Probe tools/lua/wramdump.lua (WRAM at frame AT).
- KNOWN LEFT: team pitching / top-30 pitchers header (防 勝 敗 S 回 振): its tiles are not in any LZ block, ROM or
  WRAM image found (composed at runtime?), its map is none of $B4:B792/B812 or the league defs. Tryout result
  screen + other 5 events' bubbles not seen on screen (mashing A never connects in the HR event).
- OPEN for the user: attract-mode stadium cards are Namco's own English (SYACHIHOKO, UMAKA DOME, SIKASENBEI,
  ROKKOSAN); our menus keep the series names (SHACHIHOKO, YUMMY DOME as SF3, DEER COOKIE, MT. ROKKO as SF2).
- DONE 2026-12-09 umpire calls (gfx.UMP_*, BG3 LZ 0x13BDCA + templates $84:9022..): TIME, BALL, STRIKE,
  DEAD BALL, STRIKEOUT, BALL FOUR (template swapped); BALL / STRIKE / STRIKEOUT / BALL FOUR seen in play.
- DONE 2026-12-09 substitution menu (START held ~20 frames between pitches): text.py HEADERS on sheet 0x169EB3
  (COMMAND / PH / RELIEF ... + " - SELECT", PH, PR 1B-3B, SWITCH, END, RELIEF, FIELDERS, SUBS; batting side seen,
  fielding side RELIEF/FIELDERS/SUBS not seen), batter bar (game font cells: 内外野 -> IF/OF/IOF, hand + 打ち -> RB/
  LB/SB, 打率 -> BA; 両 is now S everywhere).
- DONE 2026-12-09 fielding-side menu checked (RELIEF / FIELDERS / END, relief list). Headers: the game places noun
  and suffix at fixed columns (LDX immediates $84:ABEB..), text.HEADER_X re-places them (centred) and TIGHT writes
  the menu strings at their own length (items left-aligned as JP).
- QA tour (2026-12-09): `tools/debug/sf4_scene.sh all work/qa/sf4/runs` (+ runs_jp on the JP ROM), sheets with
  `/usr/local/bin/python3 tools/debug/tour_sf2.py sf4`, gate work/qa/sf4 (manifest + verdicts), brief
  docs/visual-qa-brief-sf4.md. Round 1: 14 ok, 7 issues, all fixed (Tryout labels/bubbles/TIME now white + dark
  shadow, OPTIONS flip bits cleared in label writes, stadium plate erase to x 45, centred headers). Recheck pending.
- release: tools/release.py has sf4; games/sf4/README.txt patched hashes are those of the current build + snes-checksum
  (refill after any rebuild). Not published: needs the user's go.
- QA gate passed 2026-12-09 (21/21 ok after 2 rechecks). Local release built: dist/sf4/Super_Famista_4_EN_v1.0.zip
  (patch SHA-1 15444c64..., patched CRC32 4ADD468A). PUBLISHED 2026-12-09 (user's go): own repo second-save/super-famista-4-en (remote
  `sf4`, same history; push main to origin, sf2, sf3 and sf4), release tag sf4-v1.0 with zip + bps. README.md has
  an SF4 section (media docs/media/sf4 from the QA tour runs).
- NEXT: SF5.

## SF5
- Recon (2026-12-09): docs/re/sf5.md (same engine as SF4: LZ `$87:804F`, metatiles `$87:8000`, string engine
  `$87:CDD1`; Dream FA dialogue interpreter `$86:F167`). Build `python3 -X utf8 tools/build_sf5.py` -> build/sf5_en.sfc
  (padded to 3 MB, grown blocks go to 0x280000+). Shared helpers: tools/lzbuild.py (SF4 too), SF4 modules loaded with
  `sf2mod.load(name, "sf4")` (games/sf5/gfx.py `sf4_edit` runs an SF4 edit on SF5's copy of a block).
- Scene tool `tools/debug/sf5_scene.sh SCENE|all OUT [ROM]` (PROBE=1: lzlog + metalog + ppudump; STR=1: string log).
  Fresh save work/sf5/blank.srm. JP runs: work/sf5/scenes_jp, probes work/sf5/p/<scene>. Play session work/sf5/m (JP,
  Dream FA to the first pitch). work/sf5/lzall = every LZ block seen (lzcat + lzlog).
- DONE names: games/sf5/names.tsv (437: 215 by glyph shape from SF2-SF4, 222 read; `check` = unsure), tools/sf5_names.py.
- DONE graphics (games/sf5/gfx.py, verified): menu header + 8 card labels (condensed tall font `tall_mask`; the menu
  chr block grows to 512 tiles), MODE/TEAM/STADIUM SELECT plates, 13 stadium names rotated in their vertical plates
  (`small_mask`), pitcher/batter font (SF4 game_font on 0x168FA3: RO, E, STAM, HR), in-game HUD (SF4 hud_font on the
  identical 0x1433F6), umpire calls (SF4 ump_calls on 0x1336B9 + BALL FOUR rows).
- DONE strings (games/sf5/text.py, SF4's text.edits): PITCHER SELECT, BATTING ORDER.
- DONE substitution menu, options (labels + value sprites; ひいき = FAVORITE team).
- DONE Dream FA dialogue (games/sf5/fa.py + fa_script.txt, `tools/sf5_script.py jp` dumps the Japanese): owner intro,
  visits, endings, the player's 11 negotiation replies (8 cells x 2 lines); Spleen 8x16 sheet over LZ 0x24A6A5;
  scripts moved to free space (the 4 `LDA #imm` replies stay in bank $86). Owner's office sign, FA save slots
  (New game / Erase), DREAM in the FA logo. Verified in Mesen (intro all pages, slots, a reply bubble, a visit).
- HOW TO REACH FA post-game (docs/re/sf5.md "RAM"): route work/sf5/fa_route.txt (INNINGS 1, Dream FA, intro) + mash;
  poke $7E:0404 (visitors' runs) = 30, then $7E:0410 (outs) = 3 in the bottom half; START after the newspaper.
  States: work/sf5/en/fa4start/s002000.mss = FA bonus screen; fa5 run = negotiation -> owner visit -> next game.
- DONE 2026-12-09 Dream FA screens (fa.py, verified): bonus screen (award names, BONUS/TOTAL, owner's bubble),
  money shown as "ddd0M" everywhere (formatters $86:E635, $86:DDD5, info line $86:C7EB patched), player pick and
  release headers (glyph tiles shared between the two: one pool), info line (position letter, B:R/T:L, HR/ER,
  salary), negotiation screen (prompt "Offer N: Name your amount", Salary, BONUS / FUNDS LEFT plates). States:
  work/sf5/en/fn/s003000.mss = pick screen, work/sf5/en/neg/s000900.mss = negotiation. After the negotiation the
  owner's office, team select and batting order are already English.
- LEFT AS IS: FA slot icons 夢1-3/消す (shaded kanji).
- DONE 2026-12-09 (gfx.py, verified): stadium capacity 人 -> person pictogram (13 table-loaded stadium pictures:
  `LZ_EXTRA` gives relocate() the table pointers), game intro stadium names (kanji sheets 0x18A444/0x26D60D),
  Kobe banner HANG IN THERE, KOBE, title logo (tools/make_logo_sf5.py -> logo.bin, force-added), intro small logo.
  States: work/sf5/en/order/scene.mss + "6 a;440 -" = intro fly-over.
- DONE 2026-12-09 league (gfx.py, trivia.py, verified): menu, team picker header (defs 0x191590 re-pointed), standings
  / team stats / player stats / schedule headers, OBJ icon bar, top-30 titles + both pages' headers (defs 0x192B2E:
  AVG moved to its middle cells, the freed 打 tiles = AB), record trivia box (14 NPB records; new 8x16 sheet over
  LZ 0x0D0000 + routines in free space via `$87:CDD1`), pre-game card (date "4/ 5 (FRI)", RANK, W, AWAY/HOME;
  weekday table $85:D678) and the three badges (OPENING DAY, JAPAN SERIES GAME n, ALL-STAR GAME).
  States: tools/debug/sf5_scene.sh league / leaguesetup; tiles load on entering a view, so rebuild the scene state.
- DONE 2026-12-09 player editor (games/sf5/editor.py, stampfont.py, text.py; verified): list strings (BATTER, PH,
  CL, MGR, ACTIVE/INACTIVE, EDIT IN/OUT DEL on sheet 0x14F876), BG1 titles PLAYER EDITOR / ENTER PLAYER DATA / SAVE
  EDITS? and data labels (defs 0x132BF5, 6 screens; 背番/人気/スタミナ shortened to free tiles for 打/守/左 which shared
  with 打順/守備/右), value glyphs R/L/S and positions MGR P C IF OF UT (sheet 0x132129, table $84:E0D9), NAME DRAW:
  ABC/abc buttons, both stamp fonts Latin (◀▶ order: upper first / lower first, blank slot after = space), help
  sprites (OBJ 0x0FB776: A DRAW, B ERASE, XY BACK, WHICH TEAM?/PLAYER?, ALL/LEFT/RIGHT, DRAW A NAME TO CONTINUE!).
  Routes: sf5_scene.sh edit + "6 a;250 -" = NAME DRAW, + "6 a;250 -" again = data screen. NOT seen in game: pitcher
  data screen (offline render only), ALL/LEFT/RIGHT step. LEFT AS IS: default names 新人くん/助っ人くん (drawn
  pictures, the player redraws them).
- DONE 2026-12-09 post-game newspaper + box score (games/sf5/paper.py, docs/re/sf5.md "Newspaper"): masthead NAMCO
  SPORTS (rotated), MIN / ATT, 16 top words, 7 bottom words + side columns, 3 cheer phrases (sprite pictures redrawn
  through their metasprites, overlapping sprites cleared under each pixel), box-score headers AB H HR RBI SB AVG /
  IP H HR K R ERA (13 tiles appended to BG2 0x22E70C), position glyphs CF LF 1B ... DH PH PR W L (font 0x26662A).
  Route: work/sf5/np_en/s000600.mss + "400 -" = newspaper, + "6 a;200 -" = box score. Seen in game: SMART MOVES /
  EASY WIN + NICE / BINGO!; the other words only in the offline preview.
- DONE 2026-12-09 at-bat result plates (paper.py RESULTS; umpire sheet 0x1336B9 tiles $80-$DF, 12 plates 32x16):
  OUT K HIT 2B 3B SOLO 2-RUN 3-RUN SLAM WALK HBP ERROR. NOT seen in game (not on screen in 2 min of mashed play,
  VRAM dumped every 30 frames: work/sf5/pld); offline preview only.
- DONE 2026-12-09 scoreboard banners (paper.py BANNERS; OBJ LZ 0x100000, 4 regions of 0x800 picked by $02C2 at
  $87:B4BC, staged at 7F:1000, metasprite $80:D5BA): GAME SET (seen in game), EXTRA INNINGS, LAST INNING, LUCKY 7
  (offline preview). The scoreboard card's stadium name was already English (EGG DOME).
- DONE 2026-12-09 team-select tags (gfx.py TAG_TEXT, OBJ 0x259246): 先攻/後攻 -> AW AY / HO ME (16x32 plates),
  DH ON / DH OFF, 夢の -> DREAM, がんばれ! -> GO GO!.
- Kept: league schedule title "4TH MONTH" (months 4-10 all take TH). Not checked: league screens reached mid-season.
- QA tour 2026-12-09: `tools/debug/sf5_scene.sh all work/qa/sf5/runs` + paper/box/gameset/teamtags shots (routes
  above), JP runs = work/sf5/scenes_jp, sheets `tools/debug/tour_sf2.py sf5`, gate work/qa/sf5 (25/25 ok, reviewed
  in this session; scoreboard scene dropped: black transition frame in EN and JP).
- RELEASE BUILT (not published): dist/sf5/Super_Famista_5_EN_v1.0.{bps,zip}, patched CRC32 9C3E393B SHA-1
  19e2965d..., patch SHA-1 2b70364e... PUBLISHED 2026-12-09 (user's go): own repo second-save/super-famista-5-en
  (remote `sf5`, same history; push main to origin, sf2, sf3, sf4 and sf5), release tag sf5-v1.0 with zip + bps.
  README.md has an SF5 section (media docs/media/sf5 from the QA tour runs). All five games released.
