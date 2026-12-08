-- Log every call of the SF1 metatile map expander ($04:F38C): index list [$38] (24-bit), metatile defs [$3C],
-- added attribute $36, destination X. Find which ROM tables build a screen's BG map.
--   emu.py ROM --script tools/lua/metalog.lua ...   -> log.txt lines "meta f<frame> idx=BB:AAAA defs=BB:AAAA add=XXXX x=XXXX"
local mem = emu.memType.snesMemory
local function rd(a) return emu.read(a, mem) end
-- SF2: --var META_ENTRY=0x049764
local at = META_ENTRY or 0x04F38C
L.on_exec(at, at, function()
  local s = emu.getState()
  local d = s["cpu.d"]
  local function w(o) return rd(d + o) | rd(d + o + 1) << 8 end
  L.log(string.format("meta f%d idx=%02X:%04X defs=%02X:%04X add=%04X x=%04X", L.frame, rd(d + 0x3A), w(0x38),
    rd(d + 0x3E), w(0x3C), w(0x36), s["cpu.x"]))
end)
