-- Log each call of an LZ decompressor with its caller (return address on the stack) and source/dest.
--   emu.py ROM --script tools/lua/lzcaller.lua --var LZ_ENTRY=0x01804F [--var SRC=0xE90F]   (SRC: only that address)
local seen = {}
L.on_exec(LZ_ENTRY, LZ_ENTRY, function()
  local s = emu.getState()
  if SRC and s["cpu.y"] ~= SRC then return end
  local sp = s["cpu.sp"]
  local rd = function(a) return emu.read(a, emu.memType.snesMemory) end
  local ret = rd(sp + 1) | (rd(sp + 2) << 8) | (rd(sp + 3) << 16)
  local key = string.format("src=%02X:%04X dst=%02X:%04X caller=%06X", s["cpu.a"] & 0xFF, s["cpu.y"], s["cpu.dbr"],
    s["cpu.x"], (ret - 3) & 0xFFFFFF)
  if not seen[key] then
    seen[key] = true
    L.log(string.format("lz f%d %s", L.frame, key))
  end
end)
