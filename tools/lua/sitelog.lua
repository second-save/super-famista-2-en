-- Log calls into the SF1 name-engine entry points ($21:8004 lineup, $21:8008 panel, $21:800C order) per frame.
local names = { [0x218004] = "lineup", [0x218008] = "panel", [0x21800C] = "order" }
local last = {}
for addr, name in pairs(names) do
  L.on_exec(addr, addr, function()
    if last[name] ~= L.frame then
      last[name] = L.frame
      local s = emu.getState()
      L.log(string.format("site %s f%d x=%04X y=%04X", name, L.frame, s["cpu.x"], s["cpu.y"]))
    end
  end)
end
