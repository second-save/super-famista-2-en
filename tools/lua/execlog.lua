-- Log CPU registers each time EXEC (24-bit address) runs, once per distinct (D, X, Y, DBR).
--   emu.py ROM --script tools/lua/execlog.lua --var EXEC=0x03807B ...   -> "exec f<frame> pc=.. a=.. x=.. y=.. d=.. dbr=.."
local seen = {}
L.on_exec(EXEC, EXEC, function()
  local s = emu.getState()
  local line = string.format("a=%04X x=%04X y=%04X d=%04X dbr=%02X", s["cpu.a"], s["cpu.x"], s["cpu.y"], s["cpu.d"],
    s["cpu.dbr"])
  if not seen[line] then
    seen[line] = true
    L.log(string.format("exec f%d pc=%06X %s", L.frame, EXEC, line))
  end
end)
