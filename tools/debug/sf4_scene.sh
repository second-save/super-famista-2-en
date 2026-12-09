#!/bin/sh
# Cold boot to an SF4 scene with a fresh save: final.png + scene.mss (savestate) in OUT_DIR.
#   tools/debug/sf4_scene.sh SCENE OUT_DIR [ROM]      (ROM default build/sf4_en.sfc; `all` runs every scene into OUT_DIR/<scene>)
#   STR=1: also log the text engine (tools/lua/strlog4.lua) and dump the PPU after each burst (tools/strsheet4.py reads it)
set -e
cd "$(dirname "$0")/../.."
export MESEN="${MESEN:-$PWD/tools/mesen/Mesen.app/Contents/MacOS/Mesen}"
S=$(python3 tools/skill.py)
scene=$1 out=$2 rom=${3:-build/sf4_en.sfc}
blank=work/sf4/blank.srm   # 8 KB of $FF: the game initializes its save
[ -f $blank ] || { mkdir -p work/sf4; python3 -c "open('$blank','wb').write(b'\xff'*8192)"; }
M="1200 -;6 start;300 -"
A="6 a;250 -"
D="6 down;20 -"
R="6 right;20 -"
VC="$M;$A;$A;$A;$A;$A"                   # One Game, vs COM, both teams picked: stadium select
T="$M;$R;$R;$A;$A;$A"                    # Tryout: name entry (1P)
SCENES="title menu mode teamselect stadium pitcher order scoreboard game sub subph best3 tryname tryprofile tryrun trythrow
        rookies league leaguestand allstar options"
case $scene in
  all)
    for s in $SCENES; do "$0" "$s" "${out:-work/sf4/scenes}/$s" "$rom"; done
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
  subph)       r="$VC;$A;$A;$A;400 -;$A;100 -;20 start;90 -;$A" ;;
  best3)       r="$M;$R;$A;$A" ;;
  tryname)     r="$T" ;;
  tryprofile)  r="$T;$A;$A;$A;6 start;300 -" ;;   # type a name first: START on an empty name does nothing
  tryrun)      r="$T;6 start;300 -;$A;$A;$A;$A;$A;$A;$A;$A;$A;$A;$A;$A;$A;$A" ;;
  trythrow)    r="$T;6 start;300 -;$A;$A;$A;$A;$A;$A;$A;$A;$A;$A;$A;$A;1800 -;$A" ;;
  rookies)     r="$M;$A;$D;$A" ;;
  league)      r="$M;$D;$A" ;;
  leaguestand) r="$M;$D;$A;$A" ;;
  allstar)     r="$M;$D;$R;$A;$A" ;;
  options)     r="$M;$D;$R;$R;$A" ;;
  *) echo "unknown scene: $scene" >&2; exit 2 ;;
esac
n=$(echo "$r" | tr ';' '\n' | awk '{s+=$1} END {print s}')
rm -rf "$out"
[ -n "$STR" ] && X="${X:-} --script tools/lua/strlog4.lua"
# shellcheck disable=SC2086
python3 "$S/scripts/emu.py" "$rom" --sav $blank --out "$out" --route-str "$r" --frames "$n" --state-out "$out/scene.mss" \
  --timeout 1500 ${X:-} >/dev/null
echo "$scene: $out/final.png ($n frames)"
