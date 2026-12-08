#!/bin/sh
# Cold boot to an SF2 scene: final.png + scene.mss (savestate) in OUT_DIR. All scenes: tools/debug/sf2_scene.sh all
#   tools/debug/sf2_scene.sh SCENE OUT_DIR [ROM]      (ROM default build/sf2_en.sfc)
# Scenes: see the case list below (`all` runs every one into OUT_DIR/<scene>).
set -e
cd "$(dirname "$0")/../.."
export MESEN="${MESEN:-$PWD/tools/mesen/Mesen.app/Contents/MacOS/Mesen}"
S=$(python3 tools/skill.py)
scene=$1 out=$2 rom=${3:-build/sf2_en.sfc}
M="900 -;6 start;250 -;10 start;250 -"
A="6 a;250 -"
D="6 down;40 -"
R="6 right;40 -"
LG="$M;$A;$A;$A;$A"                      # league: mode 1P vs COM, team, COM team -> stadium select
HN="$M;$R;$A;6 a;200 -;6 a;200 -;6 a;200 -;6 a;200 -;6 a;30 -;6 a;30 -"   # hero mode: name entry, 2 letters
DL="$M;$D;$R;$A;$A;$A;$A;$A"             # draft: round 1 candidate list
SCENES="title menu modes vs2p options password teamselect stadium pitcher lineup playball substitution scoreboard
        rokkosan america herotype heroname heroprofile heroquiz herostats allstar allstarvote draft draftlist draftpicks lottery signed news"
case $scene in
  all)
    for s in $SCENES; do "$0" "$s" "${out:-work/scenes2}/$s" "$rom"; done
    exit 0 ;;
  title)        r="900 -;6 start;250 -" ;;
  menu)         r="$M" ;;
  modes)        r="$M;$A" ;;
  vs2p)         r="$M;$A;$R" ;;
  options)      r="$M;$D;$D;$R;$A" ;;
  password)     r="$M;$D;$D;$A;$A" ;;
  teamselect)   r="$M;$A;$A" ;;
  stadium)      r="$LG" ;;
  pitcher)      r="$LG;$A" ;;
  lineup)       r="$LG;$A;$A" ;;
  playball)     r="$LG;$A;$A;6 a;120 -" ;;
  scoreboard)   r="$LG;$A;$A;6 a;120 -;500 -" ;;
  substitution) r="$LG;$A;$A;6 a;120 -;1200 -;6 start;200 -" ;;
  rokkosan)     r="$LG;$R;$A;$A;6 a;120 -;500 -" ;;
  america)      r="$LG;$D;$A;$A;6 a;120 -;500 -" ;;
  herotype)     r="$M;$R;$A;$A;$A;$A" ;;
  heroname)     r="$HN" ;;
  heroprofile)  r="$HN;6 start;120 -" ;;
  heroquiz)     r="$HN;6 start;120 -;6 a;120 -;6 a;60 -;6 a;60 -;6 a;150 -" ;;
  herostats)    r="$HN;6 start;120 -;6 a;120 -;6 a;60 -;6 a;60 -;6 a;150 -;$A;$A;$A;$A;$A;$A" ;;
  allstar)      r="$M;$D;$A;$A" ;;
  allstarvote)  r="$M;$D;$A;$A;$A" ;;
  draft)        r="$M;$D;$R;$A;$A;$A;$A" ;;
  draftlist)    r="$DL" ;;
  draftpicks)   r="$DL;$A;$A" ;;
  lottery)      r="$DL;$A;$A;$A" ;;
  signed)       r="$DL;$A;$A;$A;6 a;300 -;6 a;300 -;6 a;300 -;6 a;300 -;6 a;300 -" ;;   # lottery lost: re-pick
  news)         r="$(cat tools/routes_sf2_news.txt)"     # 1-inning game: dpforce sets the inning to 12
                X="--script tools/lua/dpforce.lua --var AT=0x01BE3E --var ABS=1 --var OFF=0x2896 --var VAL=12" ;;
  *) echo "unknown scene: $scene" >&2; exit 2 ;;
esac
n=$(echo "$r" | tr ';' '\n' | awk '{s+=$1} END {print s}')
rm -rf "$out"
# shellcheck disable=SC2086
python3 "$S/scripts/emu.py" "$rom" --out "$out" --route-str "$r" --frames "$n" --state-out "$out/scene.mss" \
  --timeout 1500 ${X:-} >/dev/null
echo "$scene: $out/final.png ($n frames)"
