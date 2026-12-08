-- Debug: each time one of AT (24-bit addresses) runs, write byte VAL at direct page offset OFF (D + OFF) in WRAM,
-- or at WRAM address OFF with --var ABS=1.
--   emu.py ROM --script tools/lua/dpforce.lua --var AT=0x05C295 --var OFF=0x1E --var VAL=1
-- SF1 newspaper: $05:C293 stores DP $1E = 1 when the player's team lost (0 in WATCH): forcing it right after
-- (AT=0x05C295) gives the loser's page: headline, quote, caption, no password label, 1-player page handler.
-- $1C bit 0 = big margin (headline $05:B852): AT=0x05B852 OFF=0x1C VAL=1.
local t = emu.memType.snesWorkRam or emu.memType.snesMemory
for _, a in ipairs(type(AT) == "table" and AT or { AT }) do
  L.on_exec(a, a, function()
    local at = ABS and OFF or (emu.getState()["cpu.d"] + OFF) & 0xFFFF
    emu.write(at, VAL, t)
    L.log(string.format("dpforce f%d pc=%06X [%04X]=%02X", L.frame, a, at, VAL))
  end)
end
