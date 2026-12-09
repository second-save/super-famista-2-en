# Super Famista series (Super Famicom): English translation

New English fan translations of Namcot's Super Famista baseball games for the Super Famicom (1992–1996).
This is our own translation, not based on Super Batter Up, the 1992 US release of the first game.
The patches hold no game data: you need your own copy of each Japanese cartridge.

![A 1-inning game in WATCH mode](docs/media/game.gif)

| | |
|---|---|
| ![Title](docs/media/title.png) | ![Menu](docs/media/menu.png) |
| ![Stadium select](docs/media/stadium.png) | ![Batting order](docs/media/lineup.png) |
| ![All-Star fan vote](docs/media/allstar.png) | ![Draft](docs/media/draft.png) |
| ![Draft lottery](docs/media/lottery.png) | ![Substitution menu](docs/media/substitution.png) |
| ![Baseball News](docs/media/news.png) | ![Post-game newspaper](docs/media/paper.png) |

| Game | Status |
|---|---|
| Super Famista (1992) | **v1.0** ([second-save/super-famista-en](https://github.com/second-save/super-famista-en/releases)) |
| Super Famista 2 (1993) | **v1.0** ([second-save/super-famista-2-en](https://github.com/second-save/super-famista-2-en/releases)) |
| Super Famista 3 (1994) | **v1.0** ([second-save/super-famista-3-en](https://github.com/second-save/super-famista-3-en/releases)) |
| Super Famista 4 (1995) | **v1.0** ([second-save/super-famista-4-en](https://github.com/second-save/super-famista-4-en/releases)) |
| Super Famista 5 (1996) | **v1.0** ([second-save/super-famista-5-en](https://github.com/second-save/super-famista-5-en/releases)) |

## Super Famista: translation status

| Part | Status |
|---|---|
| Player names (all 504) | English, full Hepburn surnames, drawn with a variable-width font; joke teams' names translated |
| Title logo, menus, modes, options, team and stadium select, pitcher select, batting order | English (graphics redrawn) |
| Draft and All-Star modes | English |
| In-game panels, umpire calls, PLAY BALL / CHANGE / GAME SET, at-bat badges, substitutions, scoreboard | English |
| Post-game newspaper (headline, captions, quotes, box score, names, password) and Baseball News screen | English |
| Team logos | Original (the real teams' logos) |

Known issues: a few names on the Namco joke teams are best guesses (Ai, Blade, Sweet, Garcia, Gori,
Wrestle, Pako, Bass, Fire Ext.); corrections welcome. 1P vs 2P uses the same screens as 1P vs COM but was
not played with a second controller.

## Patching

Download `Super_Famista_EN_v1.0.zip` from [super-famista-en releases](https://github.com/second-save/super-famista-en/releases)
and apply the BPS patch with Flips, beat or [RomPatcher.js](https://www.marcrobledo.com/RomPatcher.js/) to:

| File | Size | CRC32 | SHA-1 |
|---|---|---|---|
| Super Famista (Japan).sfc (no header) | 1,048,576 | 72D49E26 | 394e2e8b608b0cfdb9df6925773f784b8ac6a377 |

Patched ROM (2 MB): CRC32 `45639C89`, SHA-1 `b4a35dfb67aefc0ceade746bc465c81bc7198ef3`.

Tested in Mesen 2. Start from a cold boot: savestates made with the Japanese ROM keep its old graphics.

## Super Famista 2

| | |
|---|---|
| ![Title](docs/media/sf2/title.png) | ![Menu](docs/media/sf2/menu.png) |
| ![Hero type](docs/media/sf2/herotype.png) | ![Hero quiz](docs/media/sf2/heroquiz.png) |
| ![Hero stats](docs/media/sf2/herostats.png) | ![Batting order](docs/media/sf2/lineup.png) |
| ![All-Star fan vote](docs/media/sf2/allstarvote.png) | ![Draft](docs/media/sf2/draft.png) |
| ![Draft lottery](docs/media/sf2/lottery.png) | ![Post-game newspaper](docs/media/sf2/news.png) |

| Part | Status |
|---|---|
| Player names (all) | English, full Hepburn surnames, variable-width font |
| Title logo, menus, modes, options, team and stadium select, pitcher select, batting order, password screen | English (graphics redrawn) |
| Hero mode: type cards, name entry (Latin keyboard), profile, personality quiz (100 questions), stats sheet | English |
| All-Star and Draft modes | English |
| In-game panels, umpire calls, substitutions, scoreboards (every stadium) | English |
| Post-game newspaper (headlines, comics, captions, quotes, box score) | English |
| Team logos | Original (the real teams' logos) |

Known issues: 1P vs 2P uses the same screens as 1P vs COM but was not played with a second controller. The DRAFT
picture on the menu keeps its small slanted banner. Hero passwords from the Japanese game don't carry over.

Download `Super_Famista_2_EN_v1.0.zip` from
[super-famista-2-en releases](https://github.com/second-save/super-famista-2-en/releases) and apply it to:

| File | Size | CRC32 | SHA-1 |
|---|---|---|---|
| Super Famista 2 (Japan).sfc (no header) | 1,048,576 | C4DFD188 | 2b87bcb40002e49d53c2b3b351776cc6673a1e14 |

Patched ROM (2 MB): CRC32 `FA00DE9B`, SHA-1 `73fd5e614db84ddd6d0feec290494995cbd1a12b`.

## Super Famista 3

| | |
|---|---|
| ![Title](docs/media/sf3/title.png) | ![Menu](docs/media/sf3/menu.png) |
| ![League](docs/media/sf3/league.png) | ![Scouting](docs/media/sf3/scout.png) |
| ![In game](docs/media/sf3/game.png) | ![Post-game newspaper](docs/media/sf3/paper.png) |

| Part | Status |
|---|---|
| Player names (all) | English, full Hepburn surnames |
| Title logo, menus, options, team and stadium select, pitcher select, batting order | English (graphics redrawn) |
| Team edit: edit teams, scouting, growth chart, lineup, rename (Latin grid) | English |
| Score book, league (logo, setup, standings, head to head, team stats) | English |
| In-game panels, umpire calls, substitutions, relief list | English |
| Post-game newspaper (headlines, captions, quotes, box score, BALL KID 2 comics) | English |
| Team logos | Original (the real teams' logos) |

Known issues: 1P vs 2P uses the same screens as 1P vs COM but was not played with a second controller.
Battery saves from the Japanese game show their edit-team names as other letters: start a fresh save.

Download `Super_Famista_3_EN_v1.0.zip` from
[super-famista-3-en releases](https://github.com/second-save/super-famista-3-en/releases) and apply it to:

| File | Size | CRC32 | SHA-1 |
|---|---|---|---|
| Super Famista 3 (Japan).sfc (no header) | 1,048,576 | B933D0EE | d4898c3cd9e74b3196d86ae6e7992cbde1107f52 |

Patched ROM (2 MB): CRC32 `2F32BE32`, SHA-1 `8341054503d4d4f0ddb4f8b2dc303b9db0f98a29`.

## Super Famista 4

| | |
|---|---|
| ![Title](docs/media/sf4/title.png) | ![Menu](docs/media/sf4/menu.png) |
| ![Stadium select](docs/media/sf4/stadium.png) | ![Tryout profile](docs/media/sf4/tryprofile.png) |
| ![In game](docs/media/sf4/game.png) | ![Substitution menu](docs/media/sf4/sub.png) |

| Part | Status |
|---|---|
| Player names (all) | English, full Hepburn surnames |
| Title logo, menus, mode and team select, stadium select (names and descriptions), options | English (graphics redrawn) |
| Pitcher select, batting order, scoreboard card | English |
| In-game HUD, umpire calls, substitutions, relief list, batter bar | English |
| League (setup, standings, team and player stats, top-30 lists), All-Star select | English |
| Tryout (Latin name entry, profile, coach bubbles, events, result), rookie list | English |
| Team logos | Original (the real teams' logos) |

Known issues: the league's pitching-stats header is still in Japanese (built at run time, source not found).
1P vs 2P uses the same screens as 1P vs COM but was not played with a second controller.

Download `Super_Famista_4_EN_v1.0.zip` from
[super-famista-4-en releases](https://github.com/second-save/super-famista-4-en/releases) and apply it to:

| File | Size | CRC32 | SHA-1 |
|---|---|---|---|
| Super Famista 4 (Japan) (Rev 1).sfc (no header) | 2,097,152 | 8EA0DE90 | 7951c6bd66d563712e6ca57291dd9321ad00de96 |

Patched ROM (2 MB): CRC32 `4ADD468A`, SHA-1 `aeac34913aa2f139d04ca5013d0bca3fa6347489`.

## Super Famista 5

| | |
|---|---|
| ![Title](docs/media/sf5/title.png) | ![Menu](docs/media/sf5/menu.png) |
| ![Newspaper](docs/media/sf5/paper.png) | ![Box score](docs/media/sf5/box.png) |
| ![In game](docs/media/sf5/game.png) | ![Player editor](docs/media/sf5/editname.png) |

| Part | Status |
|---|---|
| Player names (all) | English, full Hepburn surnames |
| Title logo, menus, mode and team select, stadium select, options | English (graphics redrawn) |
| Pitcher select, batting order, scoreboard card, banners (GAME SET, LUCKY 7...) | English |
| In-game HUD, umpire calls, substitutions, at-bat result plates | English |
| Post-game newspaper (masthead, headlines) and box score | English |
| Dream FA (owner's dialogue, negotiation, bonus, pick and release) | English |
| League (setup, standings, stats, top-30 lists, records trivia, pre-game card) | English |
| Player editor (list, NAME DRAW in Latin letters, data screens) | English |
| Team logos | Original (the real teams' logos) |

Known issues: the Dream FA save-slot icons (夢1-3, 消す) and the editor's default names are pictures left in
Japanese. The at-bat result plates, three of the banners and most headlines were only checked in offline
renders. 1P vs 2P was not played with a second controller. Battery saves from the Japanese game keep edited
names in the old letter codes: start a fresh save.

Download `Super_Famista_5_EN_v1.0.zip` from
[super-famista-5-en releases](https://github.com/second-save/super-famista-5-en/releases) and apply it to:

| File | Size | CRC32 | SHA-1 |
|---|---|---|---|
| Super Famista 5 (Japan).sfc (no header) | 2,621,440 | 27AA431C | 276991c3b74e92ff13352025520ad504e644b4aa |

Patched ROM (3 MB): CRC32 `9C3E393B`, SHA-1 `19e2965d2477fe09980735db0a9a07a73db8aa61`.

## Building

Needs Python 3, ca65 (cc65) and the original ROMs in `rom/` (checked against `rom.sha1`).

```
python3 tools/check_rom.py                  # originals in rom/
python3 -X utf8 tools/build_sf1.py          # build/sf1_en.sfc
python3 -X utf8 tools/check.py              # tests
python3 -X utf8 tools/release.py sf1 1.0    # dist/sf1/Super_Famista_EN_v1.0.{bps,zip}
tools/debug/sf1_scene.sh all work/scenes    # cold boot to every scene in Mesen (tools/mesen)
python3 -X utf8 tools/build_sf2.py          # build/sf2_en.sfc (release: tools/release.py sf2 1.0)
tools/debug/sf2_scene.sh all work/scenes2   # SF2 scenes
python3 -X utf8 tools/build_sf3.py          # build/sf3_en.sfc (release: tools/release.py sf3 1.0)
tools/debug/sf3_scene.sh all work/scenes3   # SF3 scenes
python3 -X utf8 tools/build_sf4.py          # build/sf4_en.sfc (release: tools/release.py sf4 1.0)
tools/debug/sf4_scene.sh all work/scenes4   # SF4 scenes
python3 -X utf8 tools/build_sf5.py          # build/sf5_en.sfc (release: tools/release.py sf5 1.0)
tools/debug/sf5_scene.sh all work/scenes5   # SF5 scenes
```

## Credits

Translation and hacking by [second-save](https://github.com/second-save), made with the help of an AI
assistant (Claude) and checked in the emulator screen by screen. Super Famista © 1986 1992 Namco, Super Famista 2 © 1986 1993 Namco, Super Famista 3 © 1986 1994 Namco, Super Famista 4 © 1986 1995 Namco.

This is an unofficial fan work. No ROMs are included; please don't share patched ROMs.

If you enjoy it, you can support the work on [Ko-fi](https://ko-fi.com/second_save).
