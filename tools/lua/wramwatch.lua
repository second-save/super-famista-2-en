-- Log each distinct PC that writes WRAM $7E:LO..HI (CPU addresses), with the first address and value: finds the code
-- that fills a buffer.  emu.py ROM --script tools/lua/wramwatch.lua --var LO=0x7ED000 --var HI=0x7EDFFF
local seen = {}
local function hook(addr, value)
  local s = emu.getState()
  local pc = (s["cpu.k"] << 16) | s["cpu.pc"]
  if seen[pc] then return end
  seen[pc] = true
  L.log(string.format("wramwatch f%d pc=%06X write %06X=%02X X=%04X Y=%04X", L.frame, pc, addr, value,
    s["cpu.x"], s["cpu.y"]))
end
emu.addMemoryCallback(L.safe(hook), emu.callbackType.write, LO, HI, emu.cpuType.snes, emu.memType.snesMemory)
