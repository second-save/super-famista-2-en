-- Log 16-bit WRAM words every PEEK_EVERY frames (default 1): --var PEEK='{0x0250,0x0272}' [--var PEEK_EVERY=10]
local addrs, every = assert(PEEK, "set --var PEEK='{0x...}'"), PEEK_EVERY or 1
local t = emu.memType.snesWorkRam or emu.memType.snesMemory
L.on_frame(function(f)
  if f % every ~= 0 then return end
  local s = {}
  for _, a in ipairs(addrs) do s[#s + 1] = string.format("%04X=%04X", a, emu.read16(a, t)) end
  L.log("f" .. f .. " " .. table.concat(s, " "))
end)
