-- SF3 resumable LZ ($03:A7ED, a few hundred bytes per frame into $7F): log each fresh start (WRAM $0818 = 0) as
-- "lz f<frame> src=BB:AAAA dst=7F:XXXX caller=..." (same form as lzcaller.lua, so tools/lzdump.py reads it).
--   emu.py ROM --script tools/lua/lzlog2.lua
local seen = {}
local rd = function(a) return emu.read(a, emu.memType.snesMemory) end
L.on_exec(0x03A7ED, 0x03A7ED, function()
  local s = emu.getState()
  if rd(0x0818) | (rd(0x0819) << 8) ~= 0 then return end
  local d, dp = s["cpu.d"], 0
  local p = rd(d) | (rd(d + 1) << 8) | (rd(d + 2) << 16)
  local dst = rd(p) | (rd(p + 1) << 8)
  local src = rd(p + 3) | (rd(p + 4) << 8)
  local bank = rd(p + 5)
  local sp = s["cpu.sp"]
  local ret = rd(sp + 1) | (rd(sp + 2) << 8) | (rd(sp + 3) << 16)
  local key = string.format("src=%02X:%04X dst=7F:%04X desc=%06X caller=%06X", bank, src, dst, p, (ret - 3) & 0xFFFFFF)
  if not seen[key] then
    seen[key] = true
    L.log(string.format("lz f%d %s", L.frame, key))
  end
end)
