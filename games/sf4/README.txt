Super Famista 4 - English translation v1.0
===========================================

Unofficial fan translation of Super Famista 4 (Namcot, 1995, Super Famicom) into English.

Patching
--------
Apply Super_Famista_4_EN_v1.0.bps with Flips, Floating IPS, beat or RomPatcher.js to this ROM
(no copier header):

  Super Famista 4 (Japan) (Rev 1).sfc
  Size    2,097,152 bytes
  CRC32   8EA0DE90
  MD5     be9549b8e4091a9c3edbc0a8bdca72ea
  SHA-1   7951c6bd66d563712e6ca57291dd9321ad00de96

Patched ROM (2 MB, same size):
  CRC32   4ADD468A
  SHA-1   aeac34913aa2f139d04ca5013d0bca3fa6347489

Start a new session after patching: savestates made with the Japanese ROM carry its old graphics.
Battery saves from the Japanese ROM keep Tryout players and their names in the old letter codes:
start with a fresh save.

What is translated
------------------
  Player names (all)      English, full Hepburn surnames
  Menus and titles        English (graphics redrawn): title logo, menus, mode select, team select
                          (team plates), stadium select (names and descriptions), options
  Pre-game                Pitcher select, batting order, scoreboard card
  In-game text            HUD (HR, RBI, ERA, innings), hands and pitching styles, umpire calls,
                          substitution menus, relief list, batter bar
  League                  Setup, standings, team and player stats, top-30 lists, icon bar
  All-Star                EAST / WEST select
  Tryout                  Latin name entry, profile, coach bubbles, event HUD and table, result
                          screen and card
  Rookie list             Header and menu
  Team logos              Left as in the original (they are the teams' real logos)

Known issues
------------
- The league's pitching-stats header (ERA W L SV IP K) is still in Japanese: it is built at run time
  and its source was not found.
- The 1P vs 2P mode uses the same screens as 1P vs COM; it was not played with a second pad.

Tested in Mesen 2 from a cold boot.

Credits
-------
Translation and hacking: second-save.
Made with the help of an AI assistant (Claude), checked in the emulator screen by screen.
Super Famista 4 (c) 1986 1995 Namco. This patch contains no ROM data. Do not distribute patched ROMs.
