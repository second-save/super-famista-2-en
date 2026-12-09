-- SF4 text engines: log every string call ($87:BAC0 bytes, $87:BAEA bytes 8x16, $87:BA6A words) and dump the PPU
-- DELAY frames (default 40) after the last call of a burst, so the strings' tiles can be read from that VRAM.
--   emu.py ROM --script tools/lua/strlog4.lua [--var DELAY=40]
-- log: "str f<frame> k=<b|b2|w> src=<file offset> x=<dest> ee=<$EE> caller=<cpu addr> dump=<ppu prefix>"
local rd = function(a) return emu.read(a, emu.memType.snesMemory) end
local delay = DELAY or 40
local pending = nil
local function hook(kind)
  return function()
    local s = emu.getState()
    local sp, d = s["cpu.sp"], s["cpu.d"]
    local ret = rd(sp + 1) | (rd(sp + 2) << 8) | (rd(sp + 3) << 16)
    local addr = (ret & 0xFF0000) | (s["cpu.a"] & 0xFFFF)
    local off = ((addr & 0x7F0000) >> 1) | (addr & 0x7FFF)
    local ee = rd(d + 0xEE) | (rd(d + 0xEF) << 8)
    pending = L.frame + delay
    L.log(string.format("str f%d k=%s src=%06X x=%04X ee=%04X caller=%06X dump=ppu_%06d", L.frame, kind, off,
      s["cpu.x"] & 0xFFFF, ee, (ret - 3) & 0xFFFFFF, pending))
  end
end
local eb, eb2, ew = 0x87BAC0, 0x87BAEA, 0x87BA6A
if SF5 then eb, eb2, ew = 0x87CDD1, 0x87CDFB, 0x87CD3A end   -- --var SF5=1: same engines in SF5
L.on_exec(eb, eb, hook("b"))
L.on_exec(eb2, eb2, hook("b2"))
L.on_exec(ew, ew, hook("w"))
L.on_frame(function(f)
  if pending and f == pending then
    L.dump_ppu(string.format("ppu_%06d", f))
    pending = nil
  end
end)
