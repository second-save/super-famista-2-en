#!/bin/sh
# Cold boot to an SF3 scene with a fresh save: final.png + scene.mss (savestate) in OUT_DIR.
#   tools/debug/sf3_scene.sh SCENE OUT_DIR [ROM]      (ROM default build/sf3_en.sfc; `all` runs every scene into OUT_DIR/<scene>)
set -e
cd "$(dirname "$0")/../.."
export MESEN="${MESEN:-$PWD/tools/mesen/Mesen.app/Contents/MacOS/Mesen}"
S=$(python3 tools/skill.py)
scene=$1 out=$2 rom=${3:-build/sf3_en.sfc}
blank=work/sf3/blank.srm   # 8 KB of $FF: the game initializes its save (an all-zero one passes its check)
[ -f $blank ] || { mkdir -p work/sf3; python3 -c "open('$blank','wb').write(b'\xff'*8192)"; }
M="1200 -;6 start;250 -"
A="6 a;250 -"
D="6 down;20 -"
R="6 right;20 -"
VC="$M;6 a;200 -;6 a;200 -;6 a;250 -"          # vs COM: both teams picked (DH / order screen)
ED="$M;$D;$R;$A;$A"                              # TEAM EDIT mode menu (first edit team)
SB="$M;$R;$R;$A"                                 # SCORE BOOK page 1
SCENES="title menu teamselect order stadium stadium2 stadium3 pitcher lineup scoreboard game sub subph subpr pause
        pause1 pause2 pause3 vs2p editteams editselect editmode growth editorder editreset renamelist renamegrid
        scoutregion scoutlist book1 book2 book3 book4 book5 book6 options league leaguestand"
case $scene in
  all)
    for s in $SCENES; do "$0" "$s" "${out:-work/sf3/scenes}/$s" "$rom"; done
    exit 0 ;;
  title)       r="1200 -" ;;
  menu)        r="$M" ;;
  teamselect)  r="$M;6 a;200 -" ;;
  order)       r="$VC" ;;
  stadium)     r="$VC;$A" ;;
  stadium2)    r="$VC;$A;6 right;60 -" ;;
  stadium3)    r="$VC;$A;6 right;60 -;6 right;60 -" ;;
  pitcher)     r="$VC;$A;$A" ;;
  lineup)      r="$VC;$A;$A;$A" ;;
  scoreboard)  r="$VC;$A;$A;$A;$A" ;;
  game)        r="$VC;$A;$A;$A;$A;700 -" ;;
  sub)         r="$VC;$A;$A;$A;$A;760 -;6 start;200 -" ;;          # batting side: 代打 代走 終了
  subph)       r="$VC;$A;$A;$A;$A;760 -;6 start;200 -;$A" ;;
  subpr)       r="$VC;$A;$A;$A;$A;760 -;6 start;200 -;$D;$A" ;;
  pause)       r="$VC;$A;$A;$A;$A;700 -;6 start;200 -" ;;
  pause1)      r="$VC;$A;$A;$A;$A;700 -;6 start;200 -;$A" ;;
  pause2)      r="$VC;$A;$A;$A;$A;700 -;6 start;200 -;$D;$A" ;;
  pause3)      r="$VC;$A;$A;$A;$A;700 -;6 start;200 -;$D;$D;$A" ;;
  vs2p)      r="$M;$R;6 a;200 -" ;;
  editteams)   r="$M;6 a;200 -;6 down;6 down;6 down;6 right;6 a;200 -;6 right;6 right;6 right;6 a;250 -;$A;$A" ;;
  editselect)  r="$M;$D;$R;$A" ;;
  editmode)    r="$ED" ;;
  growth)      r="$ED;$R;6 a;300 -" ;;
  editorder)   r="$ED;$D;6 a;300 -" ;;
  editreset)   r="$ED;$D;$R;6 a;300 -" ;;
  renamelist)  r="$ED;$D;$D;6 a;300 -" ;;
  renamegrid)  r="$ED;$D;$D;6 a;300 -;6 a;300 -" ;;
  scoutregion) r="$ED;6 a;200 -" ;;
  scoutlist)   r="$ED;6 a;200 -;6 a;200 -" ;;
  book1)       r="$SB" ;;
  book2)       r="$SB;6 down;60 -" ;;
  book3)       r="$SB;6 down;60 -;6 down;60 -" ;;
  book4)       r="$SB;6 down;60 -;6 down;60 -;6 down;60 -" ;;
  book5)       r="$SB;6 down;60 -;6 down;60 -;6 down;60 -;6 down;60 -" ;;
  book6)       r="$SB;6 down;60 -;6 down;60 -;6 down;60 -;6 down;60 -;6 down;60 -" ;;
  options)     r="$M;$R;$R;$D;$A" ;;
  league)      r="$M;$D;$A" ;;
  leaguestand) r="$M;$D;$A;$A" ;;
  *) echo "unknown scene: $scene" >&2; exit 2 ;;
esac
n=$(echo "$r" | tr ';' '\n' | awk '{s+=$1} END {print s}')
rm -rf "$out"
if [ -n "$PROBE" ]; then   # PROBE=1: also LZ loads (both decompressors), metatile maps and a PPU dump of the last frame
  L=$S/scripts/lua/probes
  X="${X:-} --script tools/lua/lzcaller.lua --var LZ_ENTRY=0x01804F --script tools/lua/lzlog2.lua
     --script tools/lua/metalog3.lua --script $L/ppudump.lua"
fi
# shellcheck disable=SC2086
python3 "$S/scripts/emu.py" "$rom" --sav $blank --out "$out" --route-str "$r" --frames "$n" --state-out "$out/scene.mss" \
  --timeout 1500 ${X:-} >/dev/null
[ -n "$PROBE" ] && python3 tools/lzdump.py "rom/Super Famista 3 (Japan).sfc" work/sf3/lz_blocks "$out/log.txt" >/dev/null
echo "$scene: $out/final.png ($n frames)"
