-- Log each distinct PC that reads CPU addresses LO..HI (both $00 and $80 mirrors of a LoROM bank), with the
-- first address it read: finds the code behind a ROM table.
--   emu.py ROM --script tools/lua/romwatch.lua --var LO=0x04EA00 --var HI=0x04EDFF
local seen = {}
local function hook(addr, value)
  local s = emu.getState()
  local pc = (s["cpu.k"] << 16) | s["cpu.pc"]
  if seen[pc] then return end
  seen[pc] = true
  L.log(string.format("romwatch f%d pc=%06X read %06X=%02X X=%04X Y=%04X", L.frame, pc, addr, value,
    s["cpu.x"], s["cpu.y"]))
end
for _, m in ipairs({ 0, 0x800000 }) do
  emu.addMemoryCallback(L.safe(hook), emu.callbackType.read, LO | m, HI | m, emu.cpuType.snes,
    emu.memType.snesMemory)
end
