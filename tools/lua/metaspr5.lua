-- SF5 metasprite engine ($89:C504 LDA $8A0000,x): log each distinct metasprite list pointer ($8A:xxxx) with the
-- frame it was first drawn.  emu.py ROM --script tools/lua/metaspr5.lua
local seen = {}
L.on_exec(0x89C504, 0x89C504, function()
  local s = emu.getState()
  local x = s["cpu.x"]
  if not seen[x] then
    seen[x] = true
    L.log(string.format("metaspr f%d list=8A:%04X", L.frame, x))
  end
end)
