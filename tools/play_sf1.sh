#!/bin/sh
# Cold-boot play sessions to fixed SF1 places (graphics edits need a cold boot: states keep the old VRAM).
#   tools/play_sf1.sh draft SESSION_DIR [ROM]   -> menu, Draft, 1P vs COM, two teams, round 1 pick list
#   tools/play_sf1.sh menu  SESSION_DIR [ROM]   -> main menu
set -e
cd "$(dirname "$0")/.."
export MESEN="${MESEN:-$PWD/tools/mesen/Mesen.app/Contents/MacOS/Mesen}"
S=$(python3 tools/skill.py)
where=$1 dir=$2 rom=${3:-build/sf1_en.sfc}
p() { python3 "$S/scripts/play.py" "$dir" "$@" >/dev/null; }
rm -rf "$dir"
p --rom "$rom" --wait 900
p start --wait 250
p "start*10" --wait 250
[ "$where" = menu ] && exit 0
if [ "$where" = draft ]; then
  p "down*12" --wait 30
  p "right*12" --wait 30
  p a --wait 250      # Draft
  p a --wait 250      # 1P vs COM
  p a --wait 60       # team 1
  p a --wait 300      # team 2 -> round 1 banner
  p a --wait 250      # pick list
fi
ls "$dir"/*.png | tail -1
