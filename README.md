# Super Famista series — English translation

New English fan translations of Namcot's Super Famista baseball games for the Super Famicom (1992–1996).
Not based on Super Batter Up, the 1992 US release of the first game.

| Game | Status |
|---|---|
| Super Famista (1992) | v1.0 patch built (`dist/sf1/`), playtest pending |
| Super Famista 2 (1993) | not started |
| Super Famista 3 (1994) | not started |
| Super Famista 4 (1995) | not started |
| Super Famista 5 (1996) | not started |

## Super Famista: translation status

| Part | Status |
|---|---|
| Player names (504) | English, full Hepburn surnames, drawn with a variable-width font |
| Menus, titles, options, draft, All-Star | English (graphics redrawn) |
| In-game panels, umpire calls, result badges, substitutions, scoreboard | English |
| Post-game newspaper and Baseball News screen | English |
| Team logos | Original (real team logos) |

Base ROM: `Super Famista (Japan).sfc`, 1,048,576 bytes, CRC32 `72D49E26`,
SHA-1 `394e2e8b608b0cfdb9df6925773f784b8ac6a377`, no header. Patched: CRC32 `45639C89`.
Tested in Mesen 2 from a cold boot. Known issues: see `games/sf1/README.txt`.

Unofficial; no ROM data is included and patched ROMs must not be distributed.
Made by second-save with the help of an AI assistant (Claude).

## Building

```
python3 tools/check_rom.py                  # originals in rom/, checked against rom.sha1
python3 -X utf8 tools/build_sf1.py          # build/sf1_en.sfc
python3 -X utf8 tools/release.py sf1 1.0    # dist/sf1/Super_Famista_EN_v1.0.{bps,zip}
tools/debug/sf1_scene.sh all work/scenes    # cold boot to every scene (needs Mesen at tools/mesen)
```
