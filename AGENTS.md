# Super Famista 1-5 (Super Famicom, Namcot 1992-1996) English translation

Skill: translate-retro-game (`~/.claude/skills/translate-retro-game`; `python3 tools/skill.py` prints it). Read it
before ROM, text or QA work. Read `docs/status.md` first, then `docs/decisions.md` before asking the user anything.

## Layout
- One repo, five games. Original dumps in `rom/` (never modified, hashes in `rom.sha1`). Per-game work in
  `games/sfN/` (text, notes, build script), shared code in `tools/`. RE notes: `docs/re/sfN.md`.
- All five are LoROM, no header. Glossary shared: `glossary.md`.

## Commands (repo root, python3 -X utf8)
- ROM check: `python3 tools/check_rom.py`.
- Check: `python3 -X utf8 tools/check.py` (runs tests/test_*.py; no pytest here; pre-commit runs it).
- Smoke: `MESEN=$PWD/tools/mesen/Mesen.app/Contents/MacOS/Mesen python3 $(python3 tools/skill.py)/scripts/emu.py ROM --out work/smoke --route-str "500 -;6 start;300 -" --smoke --sheet`
- Emulator: shared Mesen at `tools/mesen` (symlink to ~/develop/tools/mesen; never download another copy). Its
  `Saves/` holds every project's saves: delete only this game's file.

## Rulings
- Edit source files only with the file-edit tool (the guard hook blocks sed -i / heredocs / python -c rewrites).
- Hooks: `git config core.hooksPath tools/hooks`.
