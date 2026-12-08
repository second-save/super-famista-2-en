#!/bin/sh
# Cold boot to an SF1 scene: final.png + scene.mss (savestate) in OUT_DIR. All scenes: tools/debug/sf1_scene.sh all
#   tools/debug/sf1_scene.sh SCENE OUT_DIR [ROM]      (ROM default build/sf1_en.sfc)
# Scenes: title menu modes options teamselect stadium pitcher lineup playball vs2p draft lottery allstar
#         scoreboard substitution news paper (news/paper: a 1-inning WATCH game, ~17k frames)
# Variants of the newspaper (loss, title, password): tools/lua/dpforce.lua on the news state, see docs/status.md.
set -e
cd "$(dirname "$0")/../.."
export MESEN="${MESEN:-$PWD/tools/mesen/Mesen.app/Contents/MacOS/Mesen}"
S=$(python3 tools/skill.py)
scene=$1 out=$2 rom=${3:-build/sf1_en.sfc}
M="900 -;6 start;250 -;10 start;250 -"
A="6 a;250 -"
case $scene in
  all)
    for s in title menu modes options teamselect stadium pitcher lineup playball vs2p draft lottery allstar \
             scoreboard substitution news paper; do "$0" "$s" "${out:-work/scenes}/$s" "$rom"; done
    exit 0 ;;
  title)        r="900 -;6 start;250 -" ;;
  menu)         r="$M" ;;
  modes)        r="$M;$A" ;;
  options)      r="$M;$A;6 right;40 -;6 down;40 -;$A" ;;
  teamselect)   r="$M;$A;$A" ;;
  stadium)      r="$M;$A;$A;$A;$A" ;;
  pitcher)      r="$M;$A;$A;$A;$A;$A" ;;
  lineup)       r="$M;$A;$A;$A;$A;$A;$A" ;;
  playball)     r="$M;$A;$A;$A;$A;$A;$A;6 a;120 -" ;;
  vs2p)         r="$M;$A;6 right;250 -;$A" ;;
  draft)        r="$M;12 down;30 -;12 right;30 -;$A;$A;6 a;60 -;6 a;300 -;$A" ;;
  lottery)      r="$M;12 down;30 -;12 right;30 -;$A;$A;6 a;60 -;6 a;300 -;$A;6 a;300 -;6 a;300 -;6 a;300 -;6 a;240 -;6 -;300 -;6 a;200 -" ;;
  allstar)      r="$M;6 down;30 -;6 a;200 -;6 a;200 -;6 a;200 -;6 a;200 -;6 a;150 -;6 a;150 -;6 a;150 -;6 a;150 -" ;;
  scoreboard)   r="$M;$A;$A;$A;$A;$A;$A;6 a;120 -;200 -;6 start;200 -" ;;
  substitution) r="$M;$A;$A;$A;$A;$A;$A;6 a;120 -;200 -;6 start;200 -;6 a;300 -;6 start;150 -" ;;
  news)         r=$(cat tools/routes_sf1_news.txt) ;;
  paper)        r="$(cat tools/routes_sf1_news.txt);6 a;560 -" ;;
  *) echo "unknown scene: $scene" >&2; exit 2 ;;
esac
n=$(echo "$r" | tr ';' '\n' | awk '{s+=$1} END {print s}')
rm -rf "$out"
python3 "$S/scripts/emu.py" "$rom" --out "$out" --route-str "$r" --frames "$n" --state-out "$out/scene.mss" \
  --timeout 1500 >/dev/null
echo "$scene: $out/final.png ($n frames)"
