#!/bin/sh
# Cold boot to an SF5 scene with a fresh save: final.png + scene.mss (savestate) in OUT_DIR.
#   tools/debug/sf5_scene.sh SCENE OUT_DIR [ROM]      (ROM default build/sf5_en.sfc; `all` runs every scene into OUT_DIR/<scene>)
#   PROBE=1: log LZ loads + metatile maps, ppudump of the last frame (ppu_<frames-1>.*)
#   STR=1: also log the text engines (tools/lua/strlog4.lua SF5=1) and dump the PPU after each burst
set -e
cd "$(dirname "$0")/../.."
export MESEN="${MESEN:-$PWD/tools/mesen/Mesen.app/Contents/MacOS/Mesen}"
S=$(python3 tools/skill.py)
scene=$1 out=$2 rom=${3:-build/sf5_en.sfc}
blank=work/sf5/blank.srm   # 8 KB of $FF: the game initializes its save
[ -f $blank ] || { mkdir -p work/sf5; python3 -c "open('$blank','wb').write(b'\xff'*8192)"; }
M="1200 -;6 start;300 -"
A="6 a;250 -"
D="6 down;20 -"
R="6 right;20 -"
VC="$M;$A;$A;$A;$A;$A;$A"                 # One Game, vs COM, both teams picked: stadium select
FA="$M;$R;$A;$A"                         # Dream FA: slot 1 new game, owner intro first box
SCENES="title menu mode teamselect stadium pitcher order scoreboard game sub faslots faintro fateam ob allstar
        league leaguesetup multi edit editname editdata options"
case $scene in
  all)
    for s in $SCENES; do "$0" "$s" "${out:-work/sf5/scenes}/$s" "$rom"; done
    exit 0 ;;
  title)       r="1200 -" ;;
  menu)        r="$M" ;;
  mode)        r="$M;$A" ;;
  teamselect)  r="$M;$A;$A" ;;
  stadium)     r="$VC" ;;
  pitcher)     r="$VC;$A" ;;
  order)       r="$VC;$A;$A" ;;
  scoreboard)  r="$VC;$A;$A;$A" ;;
  game)        r="$VC;$A;$A;$A;400 -;$A" ;;
  sub)         r="$VC;$A;$A;$A;400 -;$A;100 -;20 start;90 -" ;;   # substitution menu (START held)
  faslots)     r="$M;$R;$A" ;;
  faintro)     r="$FA;6 a;150 -;6 a;150 -;6 a;150 -" ;;
  fateam)      r="$FA;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;120 -;6 a;150 -" ;;
  ob)          r="$M;$R;$R;$R;$A;$A" ;;
  allstar)     r="$M;$R;$R;$A;$A" ;;
  league)      r="$M;$D;$A" ;;
  leaguesetup) r="$M;$D;$A;$A" ;;
  multi)       r="$M;$D;$R;$A" ;;
  edit)        r="$M;$D;$R;$R;$A;$A" ;;
  editname)    r="$M;$D;$R;$R;$A;$A;$A;$A" ;;
  editdata)    r="$M;$D;$R;$R;$A;$A;$A;$A;$A" ;;
  options)     r="$M;$D;$R;$R;$R;$A" ;;
  *) echo "unknown scene: $scene" >&2; exit 2 ;;
esac
n=$(echo "$r" | tr ';' '\n' | awk '{s+=$1} END {print s}')
rm -rf "$out"
[ -n "$STR" ] && X="${X:-} --script tools/lua/strlog4.lua --var SF5=1"
[ -n "$PROBE" ] && X="${X:-} --script tools/lua/lzlog.lua --var LZ_ENTRY=0x87804F --script tools/lua/metalog4.lua --script $S/scripts/lua/probes/ppudump.lua"
# shellcheck disable=SC2086
python3 "$S/scripts/emu.py" "$rom" --sav $blank --out "$out" --route-str "$r" --frames "$n" --state-out "$out/scene.mss" \
  --timeout 1500 ${X:-} >/dev/null
echo "$scene: $out/final.png ($n frames)"
