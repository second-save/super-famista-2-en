-- SF3 metatile map expander ($03:A75A): descriptor at [D+$00] = defs ptr (3), index ptr (3), dest (2), first index
-- row (2), rows (2), ... Logs "meta f<frame> desc=.. defs=BB:AAAA idx=BB:AAAA dst=XXXX first=N rows=N caller=..".
--   emu.py ROM --script tools/lua/metalog3.lua
local rd = function(a) return emu.read(a, emu.memType.snesMemory) end
local seen = {}
L.on_exec(0x03A75A, 0x03A75A, function()
  local s = emu.getState()
  local d = s["cpu.d"]
  local p = rd(d) | (rd(d + 1) << 8) | (rd(d + 2) << 16)
  local w = function(o) return rd(p + o) | (rd(p + o + 1) << 8) end
  local sp = s["cpu.sp"]
  local ret = rd(sp + 1) | (rd(sp + 2) << 8) | (rd(sp + 3) << 16)
  local line = string.format("desc=%06X defs=%02X:%04X idx=%02X:%04X dst=%04X first=%d rows=%d x10=%04X caller=%06X", p,
    rd(p + 2), w(0), rd(p + 5), w(3), w(6), w(8), w(10), w(12), (ret - 3) & 0xFFFFFF)
  if not seen[line] then
    seen[line] = true
    L.log(string.format("meta f%d %s", L.frame, line))
  end
end)
