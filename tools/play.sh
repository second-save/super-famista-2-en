#!/bin/sh
# play.py with the repo's Mesen: tools/play.sh SESSION [inputs..] [--wait N] (prints the new shot)
cd "$(dirname "$0")/.."
export MESEN="${MESEN:-$PWD/tools/mesen/Mesen.app/Contents/MacOS/Mesen}"
exec python3 "$(python3 tools/skill.py)/scripts/play.py" "$@"
