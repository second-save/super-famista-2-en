-- SF4 metatile map expander ($87:8000): index list at [D+$18] (words, metatile n = 32 bytes of 4x4 entries at
-- [D+$1C] + n*32), entries + [D+$16], written to $A000,x. Logs one line per distinct call:
-- "meta4 f<frame> idx=BBAAAA defs=BBAAAA add=XXXX x=XXXX caller=..".
--   emu.py ROM --script tools/lua/metalog4.lua
local rd = function(a) return emu.read(a, emu.memType.snesMemory) end
local seen = {}
L.on_exec(0x878000, 0x878000, function()
  local s = emu.getState()
  local d = s["cpu.d"]
  local p = function(o) return rd(d + o) | (rd(d + o + 1) << 8) | (rd(d + o + 2) << 16) end
  local sp = s["cpu.sp"]
  local ret = rd(sp + 1) | (rd(sp + 2) << 8) | (rd(sp + 3) << 16)
  local line = string.format("idx=%06X defs=%06X add=%04X caller=%06X", p(0x18), p(0x1C),
    rd(d + 0x16) | (rd(d + 0x17) << 8), ret & 0xFFFFFF)
  if not seen[line] then
    seen[line] = true
    L.log(string.format("meta4 f%d %s", L.frame, line))
  end
end)
