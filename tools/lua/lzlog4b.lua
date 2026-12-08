-- SF4 resumable LZ ($83:A6EB, a slice per frame into $7F): log each fresh start ([D+$50] = 0) as
-- "lz f<frame> src=BB:AAAA dst=7F:XXXX" (same form as lzlog.lua, so tools/lzdump.py reads it).
--   emu.py ROM --script tools/lua/lzlog4b.lua
local rd = function(a) return emu.read(a, emu.memType.snesMemory) end
local seen = {}
L.on_exec(0x83A6EB, 0x83A6EB, function()
  local d = emu.getState()["cpu.d"]
  local w = function(o) return rd(d + o) | (rd(d + o + 1) << 8) end
  local key = string.format("src=%02X:%04X dst=7F:%04X y=%04X d=%04X", rd(d + 0x54), w(0x52), w(0x56), w(0x50), d)
  if not seen[key] then
    seen[key] = true
    L.log(string.format("lz f%d %s", L.frame, key))
  end
end)
