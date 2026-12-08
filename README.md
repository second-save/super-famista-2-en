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
| Super Famista (1992) | **v1.0** ([Releases](../../releases)) |
| Super Famista 2 (1993) | next |
| Super Famista 3 (1994) | not started |
| Super Famista 4 (1995) | not started |
| Super Famista 5 (1996) | not started |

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

Download `Super_Famista_EN_v1.0.zip` from [Releases](../../releases) and apply the BPS patch with Flips,
beat or [RomPatcher.js](https://www.marcrobledo.com/RomPatcher.js/) to:

| File | Size | CRC32 | SHA-1 |
|---|---|---|---|
| Super Famista (Japan).sfc (no header) | 1,048,576 | 72D49E26 | 394e2e8b608b0cfdb9df6925773f784b8ac6a377 |

Patched ROM (2 MB): CRC32 `45639C89`, SHA-1 `b4a35dfb67aefc0ceade746bc465c81bc7198ef3`.

Tested in Mesen 2. Start from a cold boot: savestates made with the Japanese ROM keep its old graphics.

## Building

Needs Python 3, ca65 (cc65) and the original ROMs in `rom/` (checked against `rom.sha1`).

```
python3 tools/check_rom.py                  # originals in rom/
python3 -X utf8 tools/build_sf1.py          # build/sf1_en.sfc
python3 -X utf8 tools/check.py              # tests
python3 -X utf8 tools/release.py sf1 1.0    # dist/sf1/Super_Famista_EN_v1.0.{bps,zip}
tools/debug/sf1_scene.sh all work/scenes    # cold boot to every scene in Mesen (tools/mesen)
```

## Credits

Translation and hacking by [second-save](https://github.com/second-save), made with the help of an AI
assistant (Claude) and checked in the emulator screen by screen. Super Famista © 1986 1992 Namco.

This is an unofficial fan work. No ROMs are included; please don't share patched ROMs.

If you enjoy it, you can support the work on [Ko-fi](https://ko-fi.com/second_save).
